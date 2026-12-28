# Steam Screenshot OCR

**스팀 스크린샷 대사 추출기**

Steam 스크린샷에서 한국어 자막을 읽고, 장면별로 대사를 검색하고 복사할 수 있는 로컬 HTML 뷰어를 만듭니다. OCR은 Windows에서 실행하며 외부 서비스로 사진을 보내지 않습니다.

## 실행

Windows 10/11, Windows PowerShell 5.1, Python 3.10 이상과 해당 언어의 Windows OCR 기능이 필요합니다. 프로젝트 폴더에서 PowerShell을 열어 실행하세요.

~~~powershell
python -m pip install -r requirements.txt
python main.py scan "D:\screenshots" "data\게임 이름\2026-01-01" --game "게임 이름" --date 20260101
Start-Process "data\게임 이름\2026-01-01\index.html"
~~~

- 입력 폴더의 JPG, JPEG, PNG를 파일명 순서대로 읽습니다. 날짜를 생략하면 폴더 전체를 읽습니다. Steam 파일명 앞 8자리가 날짜입니다.
- 게임과 날짜별로 새 출력 폴더를 지정하세요. 기존 교정본이 있으면 scan은 중지합니다.
- 기본값은 화면 하단의 흰 자막입니다. 다른 게임에서는 --region 0.16 0.76 0.84 0.87 형태로 왼쪽, 위, 오른쪽, 아래 경계를 화면 비율로 지정합니다. --lang ko 및 --threshold 145 옵션으로 OCR 언어와 밝기 기준을 바꿀 수 있습니다.

## 교정과 장면 구분

첫 추출에서는 모든 사진이 기본 장면에 들어갑니다. 배경이 밝거나 글씨가 작으면 인식 오류가 생길 수 있습니다. 출력 폴더의 dialogue.json에서 frames의 text와 scene을 교정한 뒤 다시 빌드합니다. 장면별로 연속된 사진에 같은 이름을 붙입니다. 떨어진 장면은 서로 다른 이름을 사용하세요.

~~~powershell
python main.py build "data\게임 이름\2026-01-01"
~~~

- 빈 대사는 빈 문자열로 남겨 두면 사진만 표시합니다. 같은 장면에서 연속된 동일 대사는 한 항목으로 묶습니다.
- 선택적으로 각 사진에 kind(대사, 편지, 안내, 장 제목)와 region(확대할 영역)을 지정할 수 있습니다.
- index.html은 Edge에서 바로 열 수 있습니다. dialogue.txt는 장면별 텍스트입니다. photo-data에는 사진 복사와 원본 유실 시 재생성을 위한 이미지 데이터가 있습니다. 출력 폴더는 통째로 보관하세요. 원본을 옮긴 뒤 다시 빌드할 때는 frames 순서를 유지하세요.
- 목록에서 행 클릭, 세로 드래그, Shift+클릭으로 선택합니다. Ctrl+C로 선택 대사를 복사하고 Esc로 해제합니다. 사진을 열면 좌우 방향키로 이동하고 Ctrl+C로 사진을 복사합니다.

## 저장소 관리

개인 자료는 Git에서 제외되는 data 또는 output 아래에 보관합니다. 결과물에는 개인 파일 경로와 대사, 원본 사진이 포함될 수 있습니다. 공유할 때는 소스 파일만 사용하세요.

테스트는 프로젝트 루트에서 python -m unittest 명령으로 실행합니다.
