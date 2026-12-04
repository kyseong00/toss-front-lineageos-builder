# 토스 프론트 1.5세대 백업 방법

이 문서는 **토스 프론트 1.5세대(PLF02WH)** 전용입니다. PLF00WH(1세대)와 2세대에는 이 방법을 사용하지 마세요. RKDevTool의 버튼 이름은 버전에 따라 조금 다를 수 있습니다.

전체 순서는 **준비 → 드라이버 설치 → MaskROM 진입 → Loader를 RAM에 적재 → 읽기 기능 확인 → 백업 → 파일 검증**입니다. 아래 작업은 Windows PC에서 진행합니다. 백업 전에는 공장 초기화를 하지 마세요.

## 1. 준비물과 다운로드

- PLF02WH 본체와 기기에 맞는 전용 전원 어댑터
- Windows PC와 **데이터 전송이 가능한 Micro USB(마이크로 5핀) 케이블**
- 하단의 두 접점만 연결할 수 있는 끝이 가는 금속 핀셋
- 백업 저장 공간: 전체 파티션을 보관하려면 최소 20 GB, 재검증용 사본까지 만들려면 40 GB 이상 권장. 4 GB보다 큰 파일을 저장할 수 있는 NTFS 또는 exFAT 드라이브를 사용하세요.

- [RKDevTool v2.96 다운로드](https://dl.radxa.com/tools/windows/RKDevTool_Release_v2.96_zh.zip)
- [DriverAssistant v5.14 다운로드](https://dl.radxa.com/tools/windows/DriverAssitant_v5.14.zip)
- [rk3399_loader_v1.30.130.bin 직접 다운로드](https://raw.githubusercontent.com/radxa/rkbin/b25a6c897f863525bab41f8b963a615faa0d2ec1/bin/rk33/rk3399_loader_v1.30.130.bin)
- [Loader 파일 출처: Radxa rkbin 고정 커밋](https://github.com/radxa/rkbin/blob/b25a6c897f863525bab41f8b963a615faa0d2ec1/bin/rk33/rk3399_loader_v1.30.130.bin)
- [Radxa의 RKDevTool 안내 문서](https://docs.radxa.com/en/template/module/radxa-os/low-level-dev/rkdevtool)

Loader는 아래 Asata 작업기에 사용된 파일과 같은 고정 커밋의 파일입니다. 토스 공식 펌웨어나 LineageOS 설치 이미지가 아닙니다. 링크에서 웹페이지가 열리면 GitHub 파일 페이지의 **Download raw file**로 저장하세요. 파일명은 `rk3399_loader_v1.30.130.bin`, 확인한 다운로드 크기는 **454,990바이트**입니다.

## 2. 드라이버 설치와 RKDevTool 실행

두 ZIP 파일을 각각 압축 해제합니다. 먼저 DriverAssistant 폴더의 `DriverInstall.exe`를 실행하고 `Install Driver`를 누르세요. 이전 Rockchip 드라이버가 설치되어 있다면 `Uninstall Driver`를 누른 뒤 다시 설치합니다.

Loader BIN도 찾기 쉬운 폴더에 저장합니다. RKDevTool은 ZIP 안에서 바로 실행하지 말고, 압축 해제한 폴더의 `RKDevTool.exe`를 실행하세요.

### 중국어를 영어로 바꾸기

1. RKDevTool을 완전히 종료합니다.
2. `RKDevTool.exe`와 같은 폴더에 있는 `config.ini`를 메모장으로 엽니다.
3. `[Language]` 아래의 `Selected=1`을 `Selected=2`로 바꿉니다.
4. 같은 부분에 `Lang2File=English.ini`가 있는지 확인합니다.
5. `Language\English.ini` 파일이 있는지 확인한 뒤 `config.ini`를 저장하고 RKDevTool을 다시 실행합니다.

`config.ini`는 UTF-16 LE 형식입니다. 저장 형식을 바꾸면 `Loading config file failed!` 오류가 날 수 있습니다. 오류가 생기면 ZIP을 새 폴더에 다시 압축 해제하고 `Selected=1` 한 줄만 메모장에서 수정하세요.

## 3. 하단 Boot–VCC_1V5 쇼트로 MaskROM 진입하기

MaskROM은 Android가 부팅되기 전의 Rockchip 복구 모드입니다. 여기서 **쇼트**는 지정된 두 금속 접점을 핀셋으로 잠시 연결한다는 뜻입니다.

아래 사진은 [Royental의 「토스 프론트 1.5로 스마트홈 대시보드 만들기」](https://blog.naver.com/fromzip/224456299447)의 원본 이미지입니다. 원문은 하단 커버·단자와 전원/통신 연결을 소개합니다. 아래 진입 절차는 Boot–VCC_1V5 접점을 연결하는 방식입니다. 해당 글에는 상세 진입 순서가 모두 적혀 있지 않으며, 이 문서를 작성하며 실기기로 검증한 절차는 아닙니다.

![PLF02WH 하단 커버를 연 모습. 오른쪽 Micro USB 왼쪽 아래에 두 금색 접점이 보인다.](https://postfiles.pstatic.net/MjAyNjEwMjhfMjIx/MDAxNzkzMTQ1NzgzMjY2.nYmrwgn9xPlohll_b6jopfjDbMqjYYdsEDxECdtWvzgg.itQpcTbfaL5EXBkqg6ycJFPvbCK4yrmZQTRa9Z9fhc4g.JPEG/1X8A4201.JPG?type=w773)

사진 출처: Royental / 네이버 블로그(저작자 표시·비영리·변경 금지). 원본을 수정하지 않고 외부 이미지로 연결했습니다. 보이지 않으면 위 원문 링크에서 하단 사진을 확인하세요.

1. 본체 라벨이 **PLF02WH**인지 확인합니다. 전원과 USB 케이블을 모두 분리합니다.
2. 화면이 긁히지 않게 부드러운 천 위에 놓고 하단 커버를 엽니다.
3. 사진의 Micro USB 포트 옆에 있는 **`BOOT`와 `VCC_1V5`로 표시된 두 원형 금색 접점**을 찾습니다. 사진 방향에서는 기판 오른쪽에 있습니다. 실제 기판의 글씨를 기준으로 확인하고, 위치나 표기가 다르면 진행하지 마세요.
4. RKDevTool을 실행한 PC와 본체 하단 Micro USB 포트를 데이터 케이블로 연결합니다. **USB-C 형태의 전원 포트와 Micro USB 통신 포트는 용도가 다릅니다.** 전원은 기기에 맞는 전용 어댑터를 사용합니다(원문은 DC 12 V 제품으로 설명).
5. 전용 전원이 분리된 상태에서 핀셋으로 `BOOT`와 `VCC_1V5` 두 접점만 동시에 접촉시킵니다. 주변 부품이나 다른 접점에 닿지 않게 합니다.
6. 두 접점을 연결한 상태로 전용 전원을 연결합니다. RKDevTool 창 아래에 `Found One MASKROM Device`처럼 **MASKROM 장치 1대**가 표시되는지 확인합니다.
7. MaskROM 인식을 확인하면 **즉시 핀셋을 떼어 쇼트를 해제**합니다. 이후에는 전원과 USB 연결을 유지합니다. 화면이 켜지지 않아도 PC에서 MaskROM으로 인식되면 다음 단계로 갑니다.

인식되지 않으면 접촉을 계속 유지하지 말고 핀셋을 뗀 뒤 전원과 USB를 모두 분리하세요. 드라이버·데이터 케이블·PC USB 포트와 두 접점의 위치를 확인한 다음 다시 시도합니다. `LOADER`로 표시되면 MaskROM 진입에 성공한 상태는 아닙니다. 초기화 버튼을 누르거나 임의의 다른 단자를 쇼트하지 마세요.

## 4. MaskROM에서 Loader를 RAM에 임시로 올리기

[Asata의 「MaskROM에서 Loader를 RAM에 임시로 올렸다」 절](https://asata.pe.kr/912/toss-front-plf02wh-lineageos-18-1-install/)을 바탕으로 한 RKDevTool v2.96 절차입니다. **MaskROM 인식만으로 백업 준비가 끝난 것은 아닙니다.** 저장소를 읽을 수 있는 Loader를 실행해야 합니다.

1. 핀셋을 제거했고 RKDevTool이 기기를 인식하는지 확인합니다.
2. **`Advanced Function`** 탭을 엽니다.
3. **`Boot` 파일 선택 칸**에서 준비한 `rk3399_loader_v1.30.130.bin`을 선택합니다. 경로 옆의 파일 선택 버튼으로 BIN 파일을 지정하세요.
4. 같은 탭의 **`Download`** 버튼을 눌러 전송합니다. 완료될 때까지 전원과 USB를 분리하지 말고, 실패가 표시되면 다음 단계로 넘어가지 않습니다.
5. **`TestDevice`**를 눌러 성공하는지 확인합니다.
6. **`ReadCapability`**를 누르고 결과에서 **`ReadLBA: Enable`**인지 확인합니다. `Disable`이면 백업을 시작하지 말고 연결 상태와 Loader 선택부터 다시 확인합니다.

여기서 `Download`는 Loader를 **RAM에 임시 적재**하는 작업입니다. `Download Image` 탭에서 Loader 행을 선택해 `Run`을 누르거나, `Upgrade Loader`/`ul`, `EraseFlash`를 실행하는 작업과 혼동하지 마세요. 이 문서의 백업에는 저장소 쓰기나 삭제가 필요하지 않습니다.

Asata 사례에서는 RAM 적재 뒤에도 창 하단에 `MASKROM`이 남아 있었지만 `ReadLBA: Enable`로 바뀌고 읽기가 가능했습니다. 따라서 하단 문구가 `LOADER`로 바뀌는지만 보지 말고 **읽기 기능 조회 결과**를 확인하세요. 재부팅하거나 전원을 끊었다면 임시 Loader가 유지된다고 가정하지 말고, 모드와 기능을 다시 확인합니다.

## 5. 백업할 파티션 확인하기

아래는 기존에 확인된 PLF02WH 파티션 표입니다. `Get GPT` 등 파티션 조회 기능으로 **자기 기기의 시작 주소와 크기**를 확인하고 화면을 보관하세요. 표와 다르면 이 값을 그대로 사용하지 말고 실제 GPT를 기준으로 확인해야 합니다.

주소와 크기는 **512바이트 LBA(섹터)** 단위입니다. `Start`는 읽기 시작 위치, `Count`는 읽을 섹터 수이고, 기대 파일 크기는 `Count × 512`바이트입니다. 다른 모델에는 이 값을 사용하지 마세요.

| 파일명 | Start | Count | 기대 크기 |
|---|---:|---:|---:|
| EFI_part.img | `0x00000000` | `0x00002000` | 4 MiB |
| security.img | `0x00002000` | `0x00002000` | 4 MiB |
| uboot.img | `0x00004000` | `0x00002000` | 4 MiB |
| trust.img | `0x00006000` | `0x00002000` | 4 MiB |
| misc.img | `0x00008000` | `0x00002000` | 4 MiB |
| dtbo.img | `0x0000A000` | `0x00002000` | 4 MiB |
| vbmeta.img | `0x0000C000` | `0x00000800` | 1 MiB |
| boot.img | `0x0000C800` | `0x00014000` | 40 MiB |
| recovery.img | `0x00020800` | `0x0003C000` | 120 MiB |
| backup.img | `0x0005C800` | `0x000C0000` | 384 MiB |
| cache.img | `0x0011C800` | `0x000C0000` | 384 MiB |
| metadata.img | `0x001DC800` | `0x00008000` | 16 MiB |
| baseparameter.img | `0x001E4800` | `0x00000800` | 1 MiB |
| super.img | `0x001E5000` | `0x00400000` | 2 GiB |
| userdata.img | `0x005E5000` | `0x0173AFC0` | 약 11.62 GiB |

## 6. 파티션을 PC로 백업하기

**799 네 이미지 빌더**는 [README.md](README.md)에 안내된 `super.img`, `boot.img`, `vbmeta.img`, `uboot.img`, `trust.img`, `bootchain.img` 여섯 파일이 필요합니다. 표에 없는 `bootchain.img`는 Start=`0x00000000`, Count=`0x00008000`으로 추가로 읽으세요(16 MiB). 반드시 설치할 대상 단말에서 추출해야 하며, 다른 단말의 초기 로더/GPT 백업으로 대신할 수 없습니다. 개별 파티션과 bootchain을 읽는 사이에는 쓰기 작업을 하지 마세요.

자세한 백업 방법은 [디시인사이드의 `토스 프론트 관련 메모 4`](https://gall.dcinside.com/mgallery/board/view/?id=sff&no=1722898)를 참고해 주세요. 이 글은 토스 프론트 1.5세대를 기준으로 `rkDumper`와 RKDevTool을 함께 사용하는 과정을 설명합니다. 아래 내용은 작업 중 빠르게 확인할 수 있도록 핵심 순서만 정리한 것입니다.

1. 4단계에서 임시 Loader 적재와 읽기 기능 확인을 마친 연결을 유지합니다.
2. `Advanced Function` 탭에서 `TestDevice`를 누르고 성공 메시지가 나오는지 확인합니다.
3. `ReadCapability`를 눌러 `ReadLBA: Enable`인지 확인합니다. `Disable`이면 중단하세요.
4. `ExportImage`의 `Start`와 `Count`에 위 표의 값을 입력합니다.
5. `ExportImage`를 눌러 파티션을 하나씩 읽습니다.
6. 읽기가 완료되면 RKDevTool의 `Output` 폴더에 생성된 파일을 별도 백업 폴더로 복사하고 표에 나온 파일명으로 바꿉니다. 다음 읽기로 이전 파일이 덮어써지지 않도록 **매번 먼저 보관**합니다.
7. 4~6번을 반복해 필요한 파티션을 백업합니다. 가능하면 표에 있는 파티션을 모두 보관하세요.

최소한 `parameter` 화면 캡처와 `super.img`, `boot.img`, 복구 관련 파티션은 보관하는 것이 좋습니다. `vendor`와 `odm`은 `super.img` 안에 들어 있습니다. `userdata.img`에는 개인정보가 들어 있을 수 있으므로 필요할 때만 백업하고 공개하지 마세요.

### 처음 읽는 예: EFI_part.img

`Advanced Function`의 `Start`에 `0x00000000`, `Count`에 `0x00002000`을 입력하고 `ExportImage`를 누릅니다. 완료 후 출력 파일을 `EFI_part.img`로 보관합니다. 정상 기대 크기는 **4,194,304바이트(4 MiB)**입니다. 같은 방식으로 표의 나머지 항목을 읽습니다. 주소는 16진수이며 `0x`를 생략해야 하는 UI라면 뒤의 숫자를 16진수 입력 칸에 넣습니다.

## 7. 백업 파일 확인하고 보관하기

1. 파일 탐색기의 속성에서 각 파일의 **크기**를 표와 비교합니다. 디스크 할당 크기와 혼동하지 마세요. `super.img`는 정확히 **2,147,483,648바이트**여야 합니다.
2. 중요한 `super.img`는 같은 Start/Count로 한 번 더 읽어 `super_verify.img`로 보관합니다. 첫 파일을 덮어쓰지 마세요.
3. 백업 폴더에서 PowerShell을 열고 아래 명령을 실행해 두 SHA-256 값이 같은지 비교합니다.

   ```powershell
   Get-FileHash .\super.img -Algorithm SHA256
   Get-FileHash .\super_verify.img -Algorithm SHA256
   ```

4. **크기와 해시 일치만으로 정상 백업을 확정하지 마세요.** Asata 사례에서는 파일 전체가 `0xCC`로 채워진 2 GiB 불량 파일도 만들어졌습니다. 빌더의 super 메타데이터 분석·파티션 추출이 오류 없이 진행되는지까지 확인하고, geometry 또는 파티션 해석 오류가 나면 설치를 중단하고 백업을 다시 점검하세요. 구조 검사 통과도 실제 복원 부팅을 보장하는 것은 아닙니다.
5. 기기 모델·순정 빌드·백업 날짜·GPT 화면·사용한 Loader 파일명과 해시 결과를 함께 보관합니다. 설치 작업 전에 다른 드라이브에도 사본을 만드세요.

이 표의 개별 파티션 백업은 eMMC 전체의 모든 영역을 보존하는 덤프가 아닙니다. 특히 별도 하드웨어 영역인 boot0·boot1·RPMB와 디스크 끝의 예비 GPT까지 모두 포함한다고 가정하지 마세요.

## 문제가 생겼을 때

| 증상 | 확인할 것 |
|---|---|
| 장치를 찾지 못함 | DriverAssistant 설치, Micro USB 데이터 케이블, PC 직접 연결, 전용 전원 |
| 정상 Android 부팅 또는 LOADER 표시 | 전원·USB를 모두 분리하고 정확한 두 접점과 쇼트 시점을 확인한 뒤 3단계 재시도 |
| Boot 다운로드 실패 | BIN 파일명·크기, MaskROM 연결 상태, 케이블 확인. 성공 전에는 ExportImage 실행 금지 |
| `ReadLBA: Disable` | 4단계의 Boot → Download를 확인. 파일이 만들어져도 정상 백업으로 취급하지 않음 |
| 업로드 후에도 MASKROM 표시 | `TestDevice`와 `ReadCapability` 결과 확인. 문구만으로 실패라고 판단하지 않음 |
| 백업 크기 불일치 또는 빌더의 super 분석 실패 | Start/Count와 읽기 기능 확인 후 재백업. 불량 백업으로 설치 진행 금지 |

## 참고 자료

- [Royental: 토스 프론트 1.5로 스마트홈 대시보드 만들기](https://blog.naver.com/fromzip/224456299447) — 하단 단자 사진과 전원/통신 연결 참고. 원문의 공장 초기화·설치 과정은 백업 절차에 포함하지 않았습니다.
- [Asata: 토스 프론트 PLF02WH에 LineageOS 18.1 설치하기](https://asata.pe.kr/912/toss-front-plf02wh-lineageos-18-1-install/) — 임시 Loader 적재, ReadLBA 확인, 불량 백업 사례 참고.
- [Radxa rkbin: 사용한 Loader 고정 버전](https://github.com/radxa/rkbin/blob/b25a6c897f863525bab41f8b963a615faa0d2ec1/bin/rk33/rk3399_loader_v1.30.130.bin)

문서와 다운로드 링크 확인일: 2026-12-02. 위 설명은 공개 작업기와 파일을 확인해 정리했으며, 이 문서 작성 과정에서 실기기의 쇼트·백업·복원 시험을 수행한 것은 아닙니다.
