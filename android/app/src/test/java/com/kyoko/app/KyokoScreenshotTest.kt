package com.kyoko.app

import android.app.Application
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.github.takahirom.roborazzi.captureRoboImage
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.ui.KyokoAppRoot
import com.kyoko.app.ui.navigation.KyokoTab
import com.kyoko.app.ui.screens.settings.SettingsSubPage
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(
    application = Application::class,
    qualifiers = "w412dp-h915dp-xhdpi",
    sdk = [35],
)
class KyokoScreenshotTest {
    @get:Rule
    val composeRule = createComposeRule()

    private fun capture(filename: String, content: @androidx.compose.runtime.Composable () -> Unit) {
        composeRule.mainClock.autoAdvance = false
        composeRule.setContent(content)
        composeRule.mainClock.advanceTimeBy(480)
        composeRule.onRoot().captureRoboImage(filePath = "screenshots/$filename")
    }

    @Test
    fun captureWorkstationDark() = capture("01_workstation_dark.png") {
        KyokoAppRoot(client = FakeKyokoClient(theme = "dark"))
    }

    @Test
    fun captureWorkstationLight() = capture("02_workstation_light.png") {
        KyokoAppRoot(client = FakeKyokoClient(theme = "light"))
    }

    @Test
    fun captureWorkstationEmptyDark() = capture("03_workstation_empty_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark", emptyQueue = true),
            emptyGreetingOverride = "Good evening",
        )
    }

    @Test
    fun captureSearchSheetDark() = capture("04_search_torrents_sheet_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialShowSearchSheet = true,
            initialSearchQuery = "linux iso",
            initialSearchResults = listOf(
                SearchResultUi("Debian 13.0 NetInst ISO (amd64)", "magnet:?xt=urn:btih:1111", "1111", 672_000_000L, 184, 12, "distrowatch", "Software"),
                SearchResultUi("Ubuntu 24.04.2 LTS Desktop amd64", "magnet:?xt=urn:btih:2222", "2222", 5_850_000_000L, 412, 31, "archive", "Software"),
                SearchResultUi("Arch Linux 2026.12 Dual ISO", "magnet:?xt=urn:btih:3333", "3333", 1_180_000_000L, 265, 19, "torrentscsv", "Software"),
                SearchResultUi("Fedora 42 Workstation Live ISO", "magnet:?xt=urn:btih:4444", "4444", 2_410_000_000L, 198, 14, "distrowatch", "Software"),
                SearchResultUi("Linux Mint 22 Cinnamon Edition", "magnet:?xt=urn:btih:5555", "5555", 2_890_000_000L, 147, 9, "archive", "Software"),
            ),
        )
    }

    @Test
    fun captureAddDialogDark() = capture("05_add_transfer_dialog_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialShowAddDialog = true,
            initialAddText = "magnet:?xt=urn:btih:2c6b6858d61da9543d4231a71db4b1c9264b0685",
        )
    }

    @Test
    fun captureInspectorMenuDark() = capture("06_inspector_menu_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialInspectJobId = "ky_ubuntu",
        )
    }

    @Test
    fun captureUploadDark() = capture("07_upload_screen_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Upload,
            pickedUploadPath = "/storage/emulated/0/Documents/KyokoBundle",
        )
    }

    @Test
    fun captureLibraryDark() = capture("08_library_screen_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Library,
        )
    }

    @Test
    fun captureSettingsRootDark() = capture("09_settings_root_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
        )
    }

    @Test
    fun captureSettingsAppearanceFontPickerDark() = capture("10_settings_appearance_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.APPEARANCE,
        )
    }

    @Test
    fun captureSettingsAppearanceLight() = capture("11_settings_appearance_light.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "light", fontPreset = "sans"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.APPEARANCE,
        )
    }

    @Test
    fun captureSettingsStorageDark() = capture("12_settings_downloads_dark.png") {
        val fake = FakeKyokoClient(theme = "dark")
        fake.seedCategories(
            categories = listOf("Movies", "Linux", "Music"),
            rules = listOf(com.kyoko.app.engine.AutoCatRuleUi("iso,img", "Linux")),
        )
        KyokoAppRoot(
            client = fake,
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.STORAGE,
        )
    }

    @Test
    fun captureSearchEmptyDark() = capture("13_search_empty_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialShowSearchSheet = true,
        )
    }

    @Test
    fun captureSettingsNetworkDark() = capture("14_settings_network_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.NETWORK,
        )
    }

    @Test
    fun captureSettingsNotificationsDark() = capture("15_settings_notifications_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.NOTIFICATIONS,
        )
    }

    @Test
    fun captureSettingsSecurityDark() = capture("16_settings_security_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.SECURITY,
        )
    }

    @Test
    fun captureSettingsAboutDark() = capture("17_settings_about_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialSettingsSubPage = SettingsSubPage.INFO,
        )
    }

    @Test
    fun captureUpdatesDialogDark() = capture("18_updates_dialog_dark.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "dark"),
            initialTab = KyokoTab.Settings,
            initialShowUpdatesDialog = true,
        )
    }

    @Test
    fun captureLibraryLight() = capture("19_library_light.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "light"),
            initialTab = KyokoTab.Library,
        )
    }

    @Test
    fun captureUploadLight() = capture("20_upload_light.png") {
        KyokoAppRoot(
            client = FakeKyokoClient(theme = "light"),
            initialTab = KyokoTab.Upload,
            pickedUploadPath = "/storage/emulated/0/Documents/KyokoBundle",
        )
    }
}
