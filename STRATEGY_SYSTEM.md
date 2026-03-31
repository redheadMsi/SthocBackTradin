# 전략 시스템 연동 가이드 (Strategy System Guide)

이 프로젝트는 `backtrader` 기반의 백테스트를 수행하며, 소스 코드를 수정하지 않고 `config.json` 파일의 변경만으로 다양한 매매 전략과 파라미터를 교체하여 여러 종목을 동시에 테스트할 수 있도록 설계되었습니다.

## 1. 전략 동적 로딩 아키텍처

본 시스템은 **전략 레지스트리(Strategy Registry)** 패턴을 사용합니다. 
`config.json` 파일 내에 정의된 문자열 형태의 전략 이름(`"strategy": {"name": "..."}`)을 읽어와서, `strategies/__init__.py`에 등록된 실제 파이썬 클래스와 매핑하여 백테스트 엔진에 주입합니다.

## 2. 새로운 전략 추가 방법

새로운 매매 전략(예: RSI 볼린저 밴드 전략)을 추가하고 싶을 때는 다음 단계를 따릅니다.

### Step 1: 전략 클래스 작성
`strategies/` 폴더 내에 새로운 파이썬 파일(예: `my_rsi_strategy.py`)을 생성하고 `BaseStrategy`를 상속받아 로직을 구현합니다.

```python
# strategies/my_rsi_strategy.py
import backtrader as bt
from .base_strategy import BaseStrategy

class MyRSIStrategy(BaseStrategy):
    params = (
        ('rsi_period', 14),
        ('upper_bound', 70),
        ('lower_bound', 30),
    )
    
    def __init__(self):
        super().__init__()
        # 3. 다중 종목 (Multi-Target) 처리 참고
        self.inds = {}
        for d in self.datas:
            self.inds[d._name] = bt.indicators.RSI_SMA(d.close, period=self.params.rsi_period)

    def next(self):
        for d in self.datas:
            pos = self.getposition(d)
            rsi = self.inds[d._name][0]
            
            if not pos:
                if rsi < self.params.lower_bound:
                    self.order = self.buy(data=d)
            else:
                if rsi > self.params.upper_bound:
                    self.order = self.sell(data=d)
```

### Step 2: 레지스트리(Registry) 등록
`strategies/__init__.py` 파일을 열고 새로 만든 전략을 임포트한 뒤, `STRATEGY_REGISTRY` 딕셔너리에 매핑을 추가합니다.

```python
# strategies/__init__.py
from .sample_sma import SMACrossStrategy
from .my_rsi_strategy import MyRSIStrategy  # 새로 만든 전략 임포트

STRATEGY_REGISTRY = {
    "SMACrossStrategy": SMACrossStrategy,
    "MyRSIStrategy": MyRSIStrategy          # 레지스트리 등록
}
```

### Step 3: config.json 수정 및 실행
파이썬 코드 수정은 완료되었습니다. 이제 `config.json`을 열어 사용할 전략 이름과 파라미터를 입력하고 실행(`python main.py`)하기만 하면 됩니다.

```json
{
  ...
  "strategy": {
    "name": "MyRSIStrategy",
    "params": {
      "rsi_period": 14,
      "upper_bound": 80,
      "lower_bound": 20
    }
  }
}
```

## 3. 다중 종목 (Multi-Target) 처리 가이드

`config.json`의 `targets` 배열에 여러 종목이 정의될 수 있습니다. (예: 삼성전자, SK하이닉스)

### 3.1 종목명 (Name)과 티커 (Ticker)
`config.json`에서 `targets`는 다음과 같이 구성됩니다.
```json
"targets": [
  {"name": "삼성전자", "ticker": "005930.KS"},
  {"name": "SK하이닉스", "ticker": "000660.KS"}
]
```
전략 클래스 내에서 데이터 피드는 `self.datas` 리스트로 제공되며, 각 데이터 피드의 이름(`d._name`)은 `config.json`에 정의된 `name` 속성 값을 가집니다. (예: `"삼성전자"`, `"SK하이닉스"`)

### 3.2 전략 구현 시 주의점
다중 종목을 지원하는 전략을 작성할 때는, 단일 종목 피드(`self.datas[0]`)만 가정해서는 안 됩니다.
1.  **지표(Indicators) 개별 할당:** `__init__` 메서드에서 `self.datas` 리스트를 반복문으로 순회하며, 각 종목 데이터(피드)별로 지표를 별도로 설정해야 합니다. (딕셔너리에 `d._name`을 키로 저장하는 패턴 권장)
2.  **개별 주문 처리:** `next()` 메서드에서도 `self.datas`를 순회하면서, 각 종목의 포지션(`self.getposition(d)`)과 지표 값을 확인하고 매매 신호를 독립적으로 판단하여 개별적으로 주문(`self.buy(data=d)`)을 발생시켜야 합니다.
