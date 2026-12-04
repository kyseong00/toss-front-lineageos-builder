# 토스 프론트 1.5 / 순정 799 LineageOS 빌더

**`Build.bat`을 더블클릭하면 됩니다.** 대상은 토스 프론트 1.5세대 **PLF02WH / 순정 빌드 799**입니다.

기존 [toss-front-lineageos-builder](https://github.com/kyseong00/toss-front-lineageos-builder)에, 799에서 성공한 boot·vbmeta·서명 U-Boot 구성을 추가했습니다. 생성할 이미지는 **super, boot, vbmeta, uboot 네 개**입니다.

## 준비

- Windows 10/11 64비트와 인터넷 연결.
- 이 폴더를 `D:\toss-builder`처럼 영문 경로에 보관. 빌드 드라이브 여유 공간 25 GiB 이상.
- **설치할 단말에서 직접 읽은** 아래 여섯 백업 파일. 백업 방법은 [BACKUP.md](BACKUP.md)를 참고하세요.

```text
input/device799/
  super.img
  boot.img
  vbmeta.img
  uboot.img
  trust.img
  bootchain.img
```

다른 위치에 백업을 보관해도 됩니다. 백업 폴더 이름은 한글이어도 됩니다. Python과 빌드 도구는 첫 실행 시 프로젝트의 `.tools` 안에 자동으로 다운로드합니다. Python 사전 설치나 별도의 PowerShell 명령은 필요하지 않습니다.

## 실행

1. **Build.bat**을 더블클릭합니다.
2. 백업 폴더를 창으로 끌어다 놓고 Enter를 누릅니다. 그 폴더의 `super.img` 파일을 끌어다 놓아도 됩니다. 위 `input/device799`에 넣었다면 Enter만 누릅니다.
3. 표시되는 Google 앱 개인 사용 조건을 확인하고 `Y`를 입력합니다.
4. 도구 준비 → 대상 백업 검사 → 이미지 생성 → 파일 검증이 자동으로 진행됩니다.
5. 완료되면 화면에 표시된 결과 폴더의 **FLASHING.md**를 따라 RKDevTool에서 설치합니다.

첫 결과는 `output/build799`에 생성됩니다. 기존 결과가 있으면 날짜와 임의 문자열이 붙은 새 폴더에 저장하므로 이전 결과를 덮어쓰지 않습니다. 실행 로그는 `output/build-….log`에 남습니다.

## 설치와 검증 범위

스크립트는 PC에서 이미지를 생성하며 **USB 플래싱이나 userdata 초기화를 실행하지 않습니다.** 실제 설치·userdata 초기화·복원과 설치 후 점검 방법은 빌드 결과 폴더의 `FLASHING.md`에 있습니다. 사용자 데이터 초기화는 앱·계정·파일을 삭제하므로 필요한 데이터를 먼저 별도로 백업하세요.

기존 성공 사례는 사용자 보고로 부팅·일반 기능 동작이 확인되었으며 **카메라는 미검증**입니다. 같은 799라도 백업 해시·파티션 배치·초기 로더 검사를 통과해야 합니다. 이 구성은 AVB 검증을 끄며 userdata 암호화를 사용하지 않습니다.

## GitHub에 올릴 때

이 폴더는 실행용 소스·문서와 빈 input/output 폴더만 포함합니다. 실제 실행 후 생기는 `.tools`, `.work`, `input`의 백업, `output` 결과, 개인키, 이미지는 `.gitignore`로 제외됩니다. 웹 업로드에서는 제외 설정이 자동 적용되지 않을 수 있으므로 생성된 파일을 직접 선택하지 마세요.

라이선스는 [LICENSE](LICENSE), 외부 도구와 Google 앱의 조건은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 확인하세요.
