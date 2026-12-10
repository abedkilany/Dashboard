# W08-R22 dependency review (synthetic Windows pilot)

Source: R21 successful run 48361782671, artifact 16313881966.
ZIP SHA-256: fd4c07953fae5bf37c6d549ffa0e7a9fdcebd2d0d2ea0a82055f18f4d021e401.
Resolved lock SHA-256: c0bd9543a151e8fb4da4a29a47d0fcd4ed0352b013be80c30528e7946cde28ea.
Git blob: c8579b1abfd2675eca4211d77fc6aeb835ad39c6.
All 42 lock entries match inventory version/source and hosted archive hashes. All collected notice bytes match their inventory hashes. Previous 27 package entries unchanged; SDK minimums now Dart 3.13.0 and Flutter 3.47.0. The exact generated lock is committed, not manually resolved.

## New dependency review

| Package | Version | License evidence |
|---|---|---|
| cross_file | 0.3.5+5 | BSD-3-Clause |
| file_selector | 1.1.0 | BSD-3-Clause |
| file_selector_android | 0.5.2+11 | BSD-3-Clause plus aFileChooser Apache-2.0 |
| file_selector_ios | 0.5.3+7 | BSD-3-Clause |
| file_selector_linux | 0.9.4+1 | BSD-3-Clause |
| file_selector_macos | 0.9.5+2 | BSD-3-Clause |
| file_selector_platform_interface | 2.7.0 | BSD-3-Clause |
| file_selector_web | 0.9.5 | BSD-3-Clause |
| file_selector_windows | 0.9.3+6 | BSD-3-Clause |
| flutter_web_plugins | 0.0.0 SDK | shared Flutter BSD-3-Clause |
| http | 1.6.0 | BSD-3-Clause |
| http_parser | 4.1.2 | BSD-3-Clause |
| plugin_platform_interface | 2.1.8 | BSD-3-Clause |
| typed_data | 1.4.0 | BSD-3-Clause |
| web | 1.1.2 | BSD-3-Clause |

No mandatory license fees identified in these original license texts. Retain copyright, license and disclaimer/attribution texts; retain Apache notices and mark modifications where applicable. Pigeon copyright notices retained in evidence. This review approves dependency pinning for engineering validation only, not legal certification, binary redistribution or production acceptance. Preserve original notices (artifact expires 2026-12-16; recollect from pinned archives if necessary). Review actual generated runtime notices including engine/native components before any binary distribution.

Host inventory from R21: Windows Server 2022 x64, image 20261207.389.1; VS 17.14.37906.3, MSVC 14.44.35207, compiler 19.44.35230.0, CMake 3.31.6-msvc6, SDK 10.0.26100.0. Inventory SHA-256 2c0d8fef94c07cecff092d910770325c05cde41a62a478d096d2312d84736d25. Flutter 3.50.2 / Dart 3.14.2, archive hash 66e36808bef44e7eea605e13cb18e809ff6529d4fbda8bb330a0a1e6603775e8. Changed host inventory requires review before native build.

Tests, runtime launch, database migrations, compile and release remain NOT_RUN for this candidate. No product merge to main.
