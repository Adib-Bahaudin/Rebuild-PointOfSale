"""Titik masuk utama eksekusi aplikasi POS Barokah.

Modul ini mengorkestrasi siklus hidup aplikasi, bootstrap hook Velopack,
inisialisasi konfigurasi terpusat, penanganan eksepsi global, autentikasi
pengguna, serta transisi tampilan antarmuka.
"""

from __future__ import annotations

import ctypes
import importlib
import logging
import sys
import traceback
from pathlib import Path
from types import TracebackType

from bootstrap_integrity import enforce_vault_integrity

enforce_vault_integrity()

from PySide6.QtCore import (
    QAbstractAnimation,
    QCoreApplication,
    QEasingCurve,
    QPropertyAnimation,
)
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QWidget

from config import (
    APP_DATA_DIR,
    APP_ID,
    APP_NAME,
    APP_VERSION,
    DEFAULT_DB_PATH,
    IS_PRODUCTION,
    ORGANIZATION_NAME,
    PROJECT_ROOT,
    ensure_app_directories,
    get_asset_path,
)
from core.system.backup_backend import AutoUpdateBackupManager
from core.system.logging_config import setup_logging
from core.system.login_auth import LoginAuthService
from core.system.single_instance import SingleInstanceGuard, bring_window_to_front
from database.initdatabase import InitDatabase
from ui.customwindowtitlebar import (
    ICON_PATHS,
    FramelessMainWindow,
    TitleBarIconConfig,
)
from ui.kas_page import KasPage
from ui.loginpage import LoginPage
from util.core.dashboard_transaksi_helper import create_connected_dashboard
from util.core.laporan_helper import create_connected_laporan_page
from util.core.laporan_keuangan_helper import create_connected_laporan_keuangan_page
from util.core.manajemen_produk_helper import create_connected_manajemen_produk_page
from util.core.pemasukan_helper import create_connected_pemasukan_page
from util.core.pengaturan_aplikasi_helper import (
    create_connected_pengaturan_aplikasi_page,
)
from util.core.pengeluaran_helper import create_connected_pengeluaran_page
from util.core.relasi_helper import create_connected_relasi_page
from util.core.riwayat_transaksi_helper import create_connected_riwayat_page
from util.core.tambah_stok_helper import create_connected_tambah_stok_page
from util.core.user_helper import create_connected_pengaturan_user_page
from util.custommessagebox import CustomMessageBox
from util.helper.toast_helper import show_toast
from util.ui.MainShell import MainShell
from util.ui.scrollbar_manager import GlobalScrollBarManager

logger = logging.getLogger(__name__)


def run_velopack_bootstrap() -> None:
    """Menjalankan hook siklus hidup Velopack sebelum inisialisasi aplikasi.

    Fungsi ini harus dipanggil di awal eksekusi agar argumen internal Velopack
    seperti proses instalasi, pembaruan, dan penghapusan aplikasi ditangani
    secara langsung tanpa membuka antarmuka grafis.
    """
    try:
        velopack_mod = importlib.import_module("velopack")
        app_cls = getattr(velopack_mod, "App", None)
        if callable(app_cls):
            velo_app = app_cls()
            run_method = getattr(velo_app, "run", None)
            if callable(run_method):
                run_method()
    except ImportError:
        return


def handle_unhandled_exception(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback: TracebackType | None,
) -> None:
    """Menangani eksepsi yang tidak tertangkap secara global.

    Args:
        exc_type: Tipe eksepsi yang terjadi.
        exc_value: Nilai atau objek eksepsi.
        exc_traceback: Objek penelusuran balik (traceback).
    """
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    logger.critical(
        "Unhandled Exception terdeteksi:\n%s",
        "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
    )


def _run_dev_seed(target: str | None) -> int:
    """Menjalankan seeder inventaris pengembangan pada database proyek.

    Args:
        target: Path database opsional dari argumen --dev-seed.

    Returns:
        Kode status keluar, nol jika seeding berhasil.
    """
    if IS_PRODUCTION:
        logger.error("Seeder pengembangan ditolak pada mode produksi.")
        print("[GAGAL] Seeder pengembangan tidak tersedia pada mode produksi.")
        return 1
    target_path = (
        Path(target).resolve() if target else Path(DEFAULT_DB_PATH).resolve()
    )
    try:
        target_path.relative_to(Path(PROJECT_ROOT).resolve())
    except ValueError:
        logger.error("Path seeder berada di luar direktori proyek: %s", target_path)
        print(
            "[GAGAL] Path database seeder harus berada di dalam direktori proyek.",
            file=sys.stderr,
        )
        return 1
    if not target_path.is_file():
        logger.error("Database seeder tidak ditemukan: %s", target_path)
        print(
            f"[GAGAL] Database tidak ditemukan di: {target_path}",
            file=sys.stderr,
        )
        return 1
    from seed_inventory_testing import InventoryTestingSeeder

    try:
        summary = InventoryTestingSeeder(db_path=target_path).run()
    except Exception as exc:
        logger.exception("Seeder pengembangan gagal dijalankan")
        print(f"[GAGAL] Seeder pengembangan gagal: {exc}", file=sys.stderr)
        return 1
    print(f"Seeding selesai pada database: {target_path}")
    print("-" * 45)
    for table_name, total_rows in summary.items():
        print(f"{table_name:<22}: {total_rows} baris")
    return 0


def main() -> int:
    """Titik masuk utama untuk menjalankan aplikasi POS.

    Returns:
        int: Kode status keluar aplikasi kepada sistem operasi.
    """
    run_velopack_bootstrap()
    ensure_app_directories()

    try:
        app_user_model_id = f"{ORGANIZATION_NAME.lower()}.{APP_NAME.lower()}.v2"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_user_model_id)
    except (AttributeError, OSError):
        pass

    setup_logging()

    if IS_PRODUCTION:
        sys.excepthook = handle_unhandled_exception

    from database.db_vault import (
        _arm_application_session,
        _disarm_application_session,
    )

    try:
        _arm_application_session()
    except Exception as exc:
        logger.critical("Gagal mengaktifkan sesi database tepercaya: %s", exc)
        return 1

    if "--init-superuser" in sys.argv:
        from util.helper.database.init.initsuperuser import run_superuser_cli_process

        flag_idx = sys.argv.index("--init-superuser")
        target_db = (
            sys.argv[flag_idx + 1]
            if flag_idx + 1 < len(sys.argv) and sys.argv[flag_idx + 1].strip()
            else DEFAULT_DB_PATH
        )
        try:
            return run_superuser_cli_process(target_db)
        finally:
            _disarm_application_session()

    if "--dev-seed" in sys.argv:
        flag_idx = sys.argv.index("--dev-seed")
        seed_target = (
            sys.argv[flag_idx + 1]
            if flag_idx + 1 < len(sys.argv) and sys.argv[flag_idx + 1].strip()
            else None
        )
        try:
            return _run_dev_seed(seed_target)
        finally:
            _disarm_application_session()

    logger.info(
        "Aplikasi POS v%s dimulai [Mode: %s]",
        APP_VERSION,
        "Production" if IS_PRODUCTION else "Development",
    )

    QCoreApplication.setOrganizationName(ORGANIZATION_NAME)
    QCoreApplication.setApplicationName(APP_NAME)
    QCoreApplication.setApplicationVersion(APP_VERSION)

    app = QApplication(sys.argv)

    single_instance = SingleInstanceGuard(
        app_key=f"{ORGANIZATION_NAME}_{APP_ID}",
        lock_dir=APP_DATA_DIR,
        parent=app,
    )
    if not single_instance.try_acquire():
        logger.info(
            "Instans aplikasi sudah berjalan. Mengalihkan fokus ke instans aktif dan keluar."
        )
        _disarm_application_session()
        return 0

    icon_path = get_asset_path("icons/B_Logo.svg")
    app_icon = QIcon(str(icon_path))
    app.setWindowIcon(app_icon)

    GlobalScrollBarManager(app)

    auto_restore_manager = AutoUpdateBackupManager(db_path=DEFAULT_DB_PATH)
    auto_restore_result = auto_restore_manager.process_post_update_restore(APP_VERSION)
    if auto_restore_result is not None and not auto_restore_result.is_success:
        CustomMessageBox.critical(
            None,
            "Auto Restore Database Gagal",
            (
                f"{auto_restore_result.message}\n\n"
                "File backup tanpa enkripsi tetap dipertahankan agar data Anda tidak hilang."
            ),
        )
        if not DEFAULT_DB_PATH.exists():
            _disarm_application_session()
            single_instance.release()
            return 1

    db_init = InitDatabase(DEFAULT_DB_PATH)
    db_init.run()

    title_bar_config = TitleBarIconConfig.from_dict(ICON_PATHS)

    window = FramelessMainWindow(
        icon_config=title_bar_config,
        page_title="Aktivasi Lisensi",
    )
    window.setWindowIcon(app_icon)

    login_page = LoginPage()
    dashboard_window: MainShell | None = None
    active_user_id: int | None = None
    active_transitions: dict[QWidget, QPropertyAnimation] = {}

    def release_window_transitions(target_win: QWidget) -> None:
        """Menghentikan dan menghapus entri transisi yang terkait dengan jendela."""
        for win, anim in list(active_transitions.items()):
            if win is target_win or anim.targetObject() is target_win:
                active_transitions.pop(win, None)
                if anim.state() == QAbstractAnimation.State.Running:
                    anim.stop()
                anim.deleteLater()

    def animate_window_transition(show_win: QWidget, hide_win: QWidget) -> None:
        """Menjalankan animasi transisi antar jendela tanpa frame kosong.

        Jendela tujuan ditampilkan terlebih dahulu dalam keadaan maximized dan
        opasitas penuh, lalu jendela lama yang berada di atasnya dipudarkan.
        Pendekatan ini mencegah layar menjadi hitam ketika kedua jendela
        sempat berada pada opasitas mendekati nol secara bersamaan.

        Jendela sumber hanya disembunyikan (hide) agar cache halaman tetap terjaga.
        """
        previous_anim = active_transitions.pop(show_win, None)
        if previous_anim is not None:
            if previous_anim.state() == QAbstractAnimation.State.Running:
                previous_anim.stop()
            previous_anim.deleteLater()

        hide_win.setWindowOpacity(1.0)
        show_win.setWindowOpacity(1.0)
        show_win.showMaximized()
        show_win.raise_()
        show_win.activateWindow()

        hide_win.raise_()

        fade_out = QPropertyAnimation(hide_win, b"windowOpacity", show_win)
        fade_out.setDuration(200)
        fade_out.setStartValue(1.0)
        fade_out.setEndValue(0.0)
        fade_out.setEasingCurve(QEasingCurve.Type.InCubic)

        def finish_transition() -> None:
            if active_transitions.get(show_win) is fade_out:
                active_transitions.pop(show_win, None)
            fade_out.deleteLater()
            hide_win.hide()
            hide_win.setWindowOpacity(1.0)
            show_win.raise_()
            show_win.activateWindow()

        fade_out.finished.connect(finish_transition)

        active_transitions[show_win] = fade_out
        fade_out.start()

    def on_logout_requested() -> None:
        """Menangani tombol keluar di sidebar dengan kembali ke halaman login."""
        if dashboard_window is None:
            return
        logger.info("Pengguna keluar ke halaman login; cache MainShell dipertahankan")
        login_page.clear_input()
        animate_window_transition(window, dashboard_window)

    def on_login_attempt(key: str) -> None:
        """Menerima dan memproses sinyal login dari UI.

        Args:
            key: Kunci akses yang dimasukkan oleh pengguna.
        """
        nonlocal dashboard_window, active_user_id
        auth_service = LoginAuthService(DEFAULT_DB_PATH)
        result = auth_service.authenticate(key)

        if result.is_success and result.user_data is not None:
            logger.info("Login berhasil untuk user: %s", result.user_data["name"])

            user_id = int(result.user_data["id"])
            user_name = result.user_data["name"]
            user_role = result.user_data["role"]

            if dashboard_window is not None and active_user_id == user_id:
                logger.info(
                    "Menggunakan ulang MainShell dan cache halaman yang sudah ada"
                )
                dashboard_window.navigate_to("dashboard")
                animate_window_transition(dashboard_window, window)
                return

            if dashboard_window is not None:
                old_dashboard = dashboard_window
                release_window_transitions(old_dashboard)
                old_dashboard.close()
                old_dashboard.deleteLater()

            active_user_id = user_id
            dashboard_window = MainShell(
                icon_config=title_bar_config,
                page_title="Dashboard Penjualan",
            )
            dashboard_window.setWindowIcon(app_icon)
            dashboard_window.logout_requested.connect(on_logout_requested)

            dashboard_window.register_page(
                "dashboard",
                lambda: create_connected_dashboard(
                    user_name=user_name,
                    user_role=user_role,
                    db_path=DEFAULT_DB_PATH,
                ),
                title="Dashboard Penjualan",
            )
            dashboard_window.register_page(
                "history",
                lambda: create_connected_riwayat_page(
                    db_path=DEFAULT_DB_PATH,
                    cashier_name=user_name,
                    user_role=user_role,
                ),
                title="Riwayat Transaksi",
            )
            dashboard_window.register_page(
                "restock",
                lambda: create_connected_tambah_stok_page(
                    db_path=DEFAULT_DB_PATH,
                ),
                title="Tambah Stok Toko",
            )
            dashboard_window.register_page(
                "product",
                lambda: create_connected_manajemen_produk_page(
                    db_path=DEFAULT_DB_PATH,
                ),
                title="Manajemen Produk",
            )
            dashboard_window.register_page(
                "report",
                lambda: create_connected_laporan_page(
                    db_path=DEFAULT_DB_PATH,
                ),
                title="Laporan Penjualan",
            )
            dashboard_window.register_page(
                "people",
                lambda: create_connected_relasi_page(
                    db_path=DEFAULT_DB_PATH,
                    cashier_name=user_name,
                ),
                title="Pelanggan & Supplier",
            )
            dashboard_window.register_page(
                "expenses",
                lambda: KasPage(
                    pengeluaran_page=create_connected_pengeluaran_page(
                        db_path=DEFAULT_DB_PATH,
                        cashier_name=user_name,
                    ),
                    pemasukan_page=create_connected_pemasukan_page(
                        db_path=DEFAULT_DB_PATH,
                        cashier_name=user_name,
                    ),
                ),
                title="Kas Masuk dan Keluar",
            )
            dashboard_window.register_page(
                "financial_report",
                lambda: create_connected_laporan_keuangan_page(
                    db_path=DEFAULT_DB_PATH,
                ),
                title="Laporan Keuangan",
            )
            dashboard_window.register_page(
                "settings",
                lambda: create_connected_pengaturan_user_page(
                    db_path=DEFAULT_DB_PATH,
                    current_user_id=user_id,
                    current_user_role=user_role,
                ),
                title="Pengaturan Pengguna",
            )
            dashboard_window.register_page(
                "app_settings",
                lambda: create_connected_pengaturan_aplikasi_page(),
                title="Pengaturan Aplikasi",
            )

            dashboard_window.navigate_to("dashboard")
            dashboard_window.start_background_update_check()
            animate_window_transition(dashboard_window, window)
        else:
            logger.warning("Login gagal: %s", result.message)

            show_toast(
                parent=window,
                title="Login Gagal",
                message=result.message,
                is_success=False,
                duration_ms=4000,
                border_radius=5,
            )

    login_page.login_requested.connect(on_login_attempt)

    def activate_active_window() -> None:
        """Menampilkan dan memfokuskan jendela aplikasi yang sedang aktif."""
        target = (
            dashboard_window
            if dashboard_window is not None and dashboard_window.isVisible()
            else window
        )
        bring_window_to_front(target)

    single_instance.activation_requested.connect(activate_active_window)

    window.set_content_widget(login_page)
    window.show_initial_state()

    if auto_restore_result is not None and auto_restore_result.is_success:
        show_toast(
            parent=window,
            title="Auto Restore Database Selesai",
            message="Database berhasil dipulihkan dan dikunci kembali pasca-update.",
            is_success=True,
            duration_ms=4500,
            border_radius=5,
        )

    logger.info("Jendela utama ditampilkan, event loop dimulai")
    try:
        exit_code = app.exec()
    finally:
        if dashboard_window is not None:
            dashboard_window.close()
        _disarm_application_session()
        single_instance.release()
    logger.info("Aplikasi POS dihentikan dengan kode: %d", exit_code)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
