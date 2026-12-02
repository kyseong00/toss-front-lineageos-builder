# Third-party notices

이 프로젝트는 제3자 바이너리를 저장소에 포함하지 않고 원본 배포처에서 사용자의 PC로 받는다.

## LineageOS GSI

- 파일: `lineage-18.1-20240121-UNOFFICIAL-arm64_bvS.img.xz`
- 배포처: [Andy Yan GSI - SourceForge](https://sourceforge.net/projects/andyyan-gsi/files/lineage-18.x/)
- 고정 SHA-256: `EE126763EE3A03518D829C9AE08204A535342C062936B3124BD0E93E623FF941`

Android/LineageOS와 이미지에 포함된 각 구성요소의 라이선스가 적용된다. 이 프로젝트의 MIT 라이선스가 해당 이미지에 적용되는 것은 아니다.

## OpenGApps

- 파일: `open_gapps-arm64-11.0-pico-20220503.zip`
- 배포처: [OpenGApps - SourceForge](https://sourceforge.net/projects/opengapps/files/arm64/20220503/)
- 고정 SHA-256: `11C4FF4DB8CE7A7876F7D30BEC46D853E52B82CC702AA717B421A2602988112B`
- 조건: [OpenGApps README의 License 절](https://github.com/opengapps/opengapps#license)

OpenGApps 사전 빌드 패키지와 그 안의 Google 앱은 개인 사용 용도이며 공개 미러링 대상이 아니다. 빌더 실행 시 `-AcceptOpenGAppsPersonalUse`를 명시해야 한다. 생성된 Google 앱 포함 `super.img`를 공개 저장소나 릴리스에 첨부하지 않는다.

## Android logical-partition tools

- 배포처: [lpunpack_and_lpmake_cmake release 220922](https://github.com/thka2016/lpunpack_and_lpmake_cmake/releases/tag/220922)
- 사용하는 파일: `lpmake.exe`, `lpunpack.exe`, `simg2img.exe`, `cygwin1.dll`

`Setup-Tools.ps1`은 릴리스 파일을 고정 SHA-256으로 검증한다. 각 바이너리와 소스에는 업스트림의 조건이 적용된다.

## Cygwin

- 배포처: [Cygwin](https://cygwin.com/)
- 사용하는 패키지: `e2fsprogs`, `lzip`, `xz`와 필요한 런타임 의존성

설치 프로그램의 Authenticode 서명과 서명자 이름을 확인한 뒤 프로젝트 내부 `.tools`에 비관리자 방식으로 설치한다. Cygwin 및 개별 패키지의 라이선스가 적용된다.

## 799 경로에서 추가로 사용하는 도구

- CPython 3.12.10 64비트: [공식 NuGet 패키지](https://www.nuget.org/packages/python/3.12.10), SHA-256 `0EB85C2DFCCCCF1B17352DE4C397F69194035B7D37149EACC16F1147D93DE3B8`. Python의 PSF 라이선스 및 포함된 제3자 고지가 적용된다. 원본 다운로드 후 프로젝트 내부에서만 실행하며 이 소스 폴더에 바이너리를 포함하지 않는다. [Python의 NuGet 배포 안내](https://docs.python.org/3.12/using/windows.html#the-nuget-org-packages).
- AOSP mkbootimg / unpack_bootimg / gki.generate_gki_certificate: 커밋 `d2bb0af5ba6d3198a3e99529c97eda1be0b5a093`, Apache-2.0. [원본](https://android.googlesource.com/platform/system/tools/mkbootimg/+/d2bb0af5ba6d3198a3e99529c97eda1be0b5a093/).
- AOSP avbtool: 커밋 `761178607206f4cb2af79ed9eec52d8cbd814adb`, 파일에 포함된 MIT 라이선스. [원본](https://android.googlesource.com/platform/external/avb/+/761178607206f4cb2af79ed9eec52d8cbd814adb/avbtool.py).
- `plf_image.py`: [luftaquila 가이드](https://gist.github.com/luftaquila/f15c2db7a4a81bde3f6d7ba9b983d71c)의 고정 코드 블록을 다운로드해 GPT·초기 로더·Rockchip 서명을 검사한다. SHA-256 `9e1ff352fadd5105c0f8876e517ff9fd12188adab406ed4884d0cdd1b6535dac`. 제3자 원본 코드는 이 저장소에 재배포하지 않으며 이 프로젝트의 MIT 라이선스가 적용된다고 주장하지 않는다.
- 서명된 ab673 U-Boot: 같은 가이드의 원본에서 다운로드, SHA-256 `73002a889406dcb9876d1b978dbd76fcb9fd7cdf32a3b6810a06f4b9b1280555`. 제조사 펌웨어이며 이 저장소에 포함하지 않는다.
- Python cryptography: requirements-799.txt 버전 고정, PyPI에서 설치. 자체 라이선스가 적용된다.
- OpenSSL: 프로젝트 내부 Cygwin 패키지로 설치. 해당 패키지 라이선스가 적용된다.

정확한 다운로드 URL과 각 파일의 SHA-256은 scripts/fetch_799_tools.py에 기록되어 있다. 기존 검사 도구와 서명된 U-Boot 파일은 실행 전에 다시 해시를 확인한다.

## 백업과 생성 결과의 공개 제한

순정 `super.img`는 사용자가 소유한 장치에서 직접 백업해야 한다. 이 저장소는 순정 이미지, 전체 펌웨어, 개인 데이터 또는 생성된 `super.img`의 배포 권한을 부여하지 않는다.
