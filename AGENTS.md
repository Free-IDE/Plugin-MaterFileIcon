# Contributor instructions

This is the standalone Free-IDE/Plugin-MaterFileIcon native icon-theme plugin repository. Build from this root against the public FreeIDE plugin SDK 0.2.0 and a matching HuxerUI 0.5.5 SDK. Do not introduce a dependency on the FreeIDE host source tree or automatically fetch SDKs during configuration.

- Preserve package ID `freeide.material_icon` and version `1.0.0` unless a release explicitly changes it.
- Supported native targets are Windows x64 with the MSVC ABI and Android arm64. Distribution uses the SDK's native `hpk bundle` command, schema-1 package manifests and a root bundle manifest. Do not add FPK compatibility or implement a replacement archive packer.
- Preserve original bytes in `resources/raw/`, including every PNG, the icon map, upstream provenance and both license notices. Upstream updates must explicitly update provenance and verification expectations together; never regenerate icons as an incidental code change.
- `pack_icons.py` creates an internal raw image container, not a distributable archive. Keep image decoding lazy and matching independent of filesystem I/O.
- Asset validation must remain offline and use the Python standard library. Keep SDK URLs and checksums in `tools/sdk-lock.json`; verify downloads against release checksums before extraction.
- Run `python3 tools/verify_assets.py` and `python3 -m unittest discover -s tests -p 'test_*.py' -v` after asset/tool changes. Run standalone C++ tests with `cmake -S . -B build/tests -DMATERIAL_ICON_BUILD_PLUGIN=OFF -DMATERIAL_ICON_BUILD_TESTS=ON`, `cmake --build build/tests`, and `ctest --test-dir build/tests --output-on-failure` after matching changes.
- Clearly distinguish offline checks, actual native compilation/bundling and GUI installation/rendering validation in reports. Do not claim a platform or GUI test that was not performed.
- Keep generated build output, downloaded SDKs and HPK archives out of source control. Retain source and third-party attribution notices.
