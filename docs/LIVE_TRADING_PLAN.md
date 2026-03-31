# SthocBackTradin 라이브 트레이딩 (키움증권 연동) 개발 계획

## 현재 진행 상태
현재 프로젝트는 `backtrader`를 활용하여 과거 데이터를 통한 백테스트 환경 구축을 완료하고, 키움증권 OpenAPI와의 실시간 연동(`--live` 옵션) 기능을 추가하는 작업에 착수했습니다. 오늘 작업으로 키움증권 연동을 위한 기본적인 브로커(`KiwoomBroker`)와 데이터 피드 뼈대 구조를 마련했습니다.

## 완료된 작업 내역
1. **Live Data Feed 골격 구성**
   - `data_loader.py`에 `--live` 옵션 시 동작할 `LiveDataFeed` 클래스 생성.
2. **Kiwoom Broker 골격 구성**
   - `brokers/kiwoom_broker.py`에 `bt.BrokerBase`를 상속받은 `KiwoomBroker` 클래스 스켈레톤 작성.
   - 키움 API 호출과 백트레이더 내부 이벤트(`buy`, `sell` 등) 맵핑 인터페이스 작성.
3. **키움 API 코어 모듈 구성**
   - `kiwoom_api/core.py` 생성 및 `PyQt5.QAxContainer.QAxWidget`을 활용한 키움 COM 객체 로드 뼈대(로그인 시그널 등록 등) 작성.
4. **리포트 한글 인코딩 버그 수정**
   - Windows 터미널에서 이모지 출력 시 발생하는 `cp949` 오류 수정 (`utils/performance.py` 텍스트 수정 및 tabulate 적용).
   - 차트 출력 시 한글 폰트(Malgun Gothic) 깨짐 방지 코드 추가 (`main.py`).

---

## 향후 작업 진행 시 주의사항 (필독)

**키움 OpenAPI는 오직 32비트(32-bit) Windows 파이썬 환경에서만 동작합니다.**
다음 작업을 이어서 진행하기 전에, 반드시 다음 환경이 세팅되어야 합니다.

1. **32비트 파이썬/아나콘다 가상환경 구축** (현재 64비트 아나콘다 사용 중으로 확인됨)
   - `conda` 또는 공식 파이썬에서 32비트 환경 구축 후 패키지(`backtrader`, `PyQt5`, `pandas` 등)를 재설치해야 합니다.
2. **키움증권 OpenAPI+ 모듈 설치**
   - 키움증권 홈페이지에서 OpenAPI 모듈(OCX) 설치.
3. **모의투자 계좌 신청 및 KOA StudioSA 접속 확인**
   - 홈페이지에서 상시 모의투자를 가입하고 KOA StudioSA 프로그램으로 정상 로그인 여부 확인.

---

## 다음 진행 목표 (Next Steps)

1. **키움 OpenAPI 로그인 및 계좌 정보 동기화 완료**
   - `KiwoomBroker._login()` 및 `_sync_account()` 메서드를 완성하여 계좌 잔고(예수금)와 기존 보유 종목(포지션)을 Backtrader의 내부 지갑으로 동기화.
2. **실시간 데이터(틱/호가) 수신 및 큐(Queue) 처리 연동**
   - `kiwoom_api/core.py`에서 `OnReceiveRealData` 이벤트를 처리하여 `LiveDataFeed`가 읽어갈 수 있도록 큐에 데이터를 밀어 넣는(Push) 로직 구현.
3. **주문(Order) 전송 및 체결 통보 연동**
   - `KiwoomBroker.submit()`에서 전략 발생 시그널을 `SendOrder`로 실제 증권사 서버로 발송.
   - `OnReceiveChejanData` 이벤트(체결 통보)를 수신하여 `order.accept()`, `order.completed()` 등 Backtrader 엔진에 상태 갱신 통보.
4. **이벤트 루프(Event Loop) 통합 관리**
   - Backtrader 엔진의 메인 스레드(`cerebro.run()`)와 PyQt5의 GUI 스레드(`QApplication.exec_()`)가 충돌하지 않도록 멀티스레딩 또는 비동기 구조로 안전하게 엮는 작업.