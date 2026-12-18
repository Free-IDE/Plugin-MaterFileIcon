# Material Icon Theme for FreeIDE

Standalone source repository for the `freeide.material_icon` native plugin, version **1.0.0**. It implements FreeIDE's `freeide.icon-themes` extension point through Lib-PluginKit. Supported targets include **Linux arm64 and x86_64 (glibc)**, **Windows x64 (MSVC ABI)**, **macOS arm64** and **Android arm64**. Build against the public **FreeIDE plugin SDK 0.2.0**; a FreeIDE source checkout is not required.

The repository contains the original **1,192 64×64 PNGs** and **13,323 associations** from XIDE's Material Icon Theme 5.39.0 export, including light variants and file, language, folder, open-folder and root matching. The export used the Angular icon pack and resvg 0.45.1. These counts are checked from the actual files by the offline verifier.

## Linux desktop

Use the shared HuxerUI 0.8.0 SDK and the matching FreeIDE Release SDK exported by the host. Build the host with `FREEIDE_ENABLE_DESKTOP_PLUGINS=ON` and the `FreeIDE-plugin-sdk` target. Set `FREEIDE_PLUGIN_SDK` to the exported `plugin-sdk/FreeIDE/Release` directory and `HUXERUI_HOME` to the framework SDK. The module checks the host ABI and icon-theme v1 contract at compile time.

```sh
cmake -S . -B build/linux -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DFREEIDE_PLUGIN_SDK="$FREEIDE_PLUGIN_SDK" -DHUXERUI_HOME="$HUXERUI_HOME"
cmake --build build/linux
mkdir -p dist
"$FREEIDE_PLUGIN_SDK/hpk" bundle build/linux/packages/freeide-material-icon/Release \
  --output "dist/material-file-icon-1.0.0-linux-$(uname -m).hpk"
FreeIDE plugin install "$PWD/dist/material-file-icon-1.0.0-linux-$(uname -m).hpk" --yes
FreeIDE plugin list
```

Restart the plugin-enabled FreeIDE after command-line installation. Use the same application data directory when installing and launching.

## Windows and Android preview SDKs

Download the ZIP for each target from the [FreeIDE v0.2.0-preview.1 release](https://github.com/Free-IDE/FreeIDE/releases/tag/v0.2.0-preview.1). Compare its SHA-256 against the release's [SHA256SUMS](https://github.com/Free-IDE/FreeIDE/releases/download/v0.2.0-preview.1/SHA256SUMS) **before extracting**. The exact URLs and published hashes are recorded in [sdk-lock.json](tools/sdk-lock.json). No build step automatically downloads an SDK.

```powershell
Get-FileHash FreeIDE-plugin-sdk-0.2.0-windows-x86_64.zip -Algorithm SHA256
Expand-Archive FreeIDE-plugin-sdk-0.2.0-windows-x86_64.zip .sdk
```

Use CMake 3.24+, Python 3, and a matching **HuxerUI 0.5.5 SDK** with its resource compiler (`hrc`) available for the build host. Windows requires shared HuxerUI and a compiler targeting the x64 MSVC ABI. Android requires HuxerUI built for arm64-v8a with a compatible NDK and C++ runtime; use the same toolchain/configuration as the matching FreeIDE SDK. SDK ABI identity is enforced by the native plugin contract.

## Build Windows x64

Run from this repository's root, setting the two SDK paths to your extracted SDKs:

```powershell
cmake -S . -B build/windows `
  -G "Visual Studio 17 2022" -A x64 `
  -DHUXERUI_HOME=C:/SDK/HuxerUI-0.5.5 `
  -DFREEIDE_PLUGIN_SDK="$PWD/.sdk/FreeIDE-plugin-sdk-0.2.0-windows-x86_64"
cmake --build build/windows --config Release --target freeide-material-icon-package
```

A Ninja cross-build may also use the Windows x64 MSVC-ABI toolchain matching the SDK, with `-DCMAKE_BUILD_TYPE=Release`.

## Build Android arm64

This example uses a POSIX shell, an Android NDK toolchain and a HuxerUI Android SDK. Adjust the paths and Android API level to match your SDK build. The released Android plugin SDK configuration is `RelWithDebInfo`.

```sh
cmake -S . -B build/android -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DHUXERUI_HOME=/path/to/HuxerUI-0.5.5-android \
  -DFREEIDE_PLUGIN_SDK="$PWD/.sdk/FreeIDE-plugin-sdk-0.2.0-android-arm64"
cmake --build build/android --target freeide-material-icon-package
```

Cross-compilation requires host-runnable SDK tools. The SDK includes the host-tool CMake support and tool sources; provide a suitable host C++ compiler if a host tool must be compiled. Keep HuxerUI's host `hrc` available as required by its SDK.

## Bundle and install the native HPK

CMake generates native schema-1 package directories. Use the **SDK's `hpk` executable** to produce a distribution archive; do not ZIP a directory and rename it. From Windows, bundle the Windows output:

```powershell
& ".sdk/FreeIDE-plugin-sdk-0.2.0-windows-x86_64/hpk.exe" bundle `
  build/windows/packages/freeide-material-icon/Release `
  --output material-file-icon-1.0.0.hpk
```

To include both targets in one bundle, copy the generated Android package directory to the bundling machine and pass both directories:

```powershell
& ".sdk/FreeIDE-plugin-sdk-0.2.0-windows-x86_64/hpk.exe" bundle `
  build/windows/packages/freeide-material-icon/Release `
  build/android/packages/freeide-material-icon/RelWithDebInfo `
  --output material-file-icon-1.0.0.hpk
```

The native bundle has a root `bundle.json`; FreeIDE selects the matching target. Install the `.hpk` using **Edit → Plugins → Install plugin…**. FreeIDE 0.2.0 uses native HPK packages and does not accept legacy FPK archives. Successful compilation and bundling do not establish that installation and icon rendering have been tested in the GUI.

## Offline checks

These checks require no SDK or network access:

```sh
python3 tools/verify_assets.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
cmake -S . -B build/tests \
  -DMATERIAL_ICON_BUILD_PLUGIN=OFF -DMATERIAL_ICON_BUILD_TESTS=ON
cmake --build build/tests
ctest --test-dir build/tests --output-on-failure
```

The verifier checks PNG signatures, CRCs, dimensions and decompressed pixel streams; map syntax, defaults, references, duplicate selectors and safe asset paths; exact export counts; provenance and bundled license notices. CI runs these checks on Linux. Pushes also build HPK packages on Linux x86-64, Windows x64 and macOS arm64.

File matching tries the most specific relative path, filename, longest compound extension, optional language ID, then the default file icon. Paths accept either slash style and ASCII case folding. Folder matching uses open or closed tables, considers root associations when applicable, and falls back to the appropriate generic folder/root icon. Light entries override normal entries for the same key.

[pack_icons.py](pack_icons.py) combines the original PNG bytes into one internal HuxerUI raw asset to reduce resource opens. It is not the HPK archive tool. The map, provenance and licenses remain bundled alongside it. Icons are decoded lazily and cached; name resolution performs no file I/O.

## Attribution

Plugin source is MIT licensed under [LICENSE](LICENSE), retaining the original FreeIDE copyright. The icon export retains its separate [Material Icon Theme MIT license](resources/raw/LICENSE), [upstream provenance](resources/raw/upstream.json), and [original map](resources/raw/icon-theme.map). [Lib-PluginKit's MIT notice](resources/raw/LICENSE-Lib-PluginKit.txt) is preserved in the resources. Upstream icons originate at [Material Icon Theme commit a7ffd480d308a153b95cf241999dbaaa58bf4992](https://github.com/material-extensions/vscode-material-icon-theme/tree/a7ffd480d308a153b95cf241999dbaaa58bf4992).
