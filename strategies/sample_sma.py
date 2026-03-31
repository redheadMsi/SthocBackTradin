import backtrader as bt
from .base_strategy import BaseStrategy

class SMACrossStrategy(BaseStrategy):
    """
    단순 이동평균선(SMA) 교차 전략 (골든크로스 / 데드크로스)
    단기 이평선이 장기 이평선을 상향 돌파하면 매수, 하향 이탈하면 매도.
    최적화를 위한 파라미터를 가지고 있습니다.
    """
    params = (
        ('fast_period', 10),   # 단기 이동평균 기간
        ('slow_period', 50),   # 장기 이동평균 기간
    )

    def __init__(self):
        super().__init__()
        
        # 다중 종목을 지원하기 위해 지표를 딕셔너리로 관리
        self.inds = {}
        for data in self.datas:
            sma_fast = bt.indicators.SimpleMovingAverage(data.close, period=self.params.fast_period)
            sma_slow = bt.indicators.SimpleMovingAverage(data.close, period=self.params.slow_period)
            crossover = bt.indicators.CrossOver(sma_fast, sma_slow)
            
            self.inds[data._name] = {
                'crossover': crossover
            }

    def next(self):
        """매 바(Bar/Day)마다 호출되는 메인 로직"""
        # 현재 처리 중인 주문이 있다면 다른 행동 금지
        if self.order:
            return

        # 모든 데이터 피드(종목)에 대해 순회하며 처리
        for data in self.datas:
            name = data._name
            crossover = self.inds[name]['crossover'][0]
            pos = self.getposition(data)

            # 아직 포지션이 없다면 (매수 전)
            if not pos:
                # 골든크로스 발생 (단기 > 장기 돌파)
                if crossover > 0:
                    self.log(f"[{name}] 골든크로스 매수 신호 발생 (가격 {data.close[0]:.2f})")
                    
                    # 여러 종목을 다루기 위해 보유 현금의 일부만 사용 (예: 현금의 10% / (총 데이터피드 수))
                    cash = self.broker.getcash()
                    target_invest = (cash * 0.95) / len(self.datas)
                    size = target_invest / data.close[0]
                    
                    self.order = self.buy(data=data, size=size)
                    
            # 이미 포지션이 있다면 (매수 후 보유 중)
            else:
                # 데드크로스 발생 (단기 < 장기 하향이탈)
                if crossover < 0:
                    self.log(f"[{name}] 데드크로스 매도 신호 발생 (가격 {data.close[0]:.2f})")
                    self.order = self.sell(data=data, size=pos.size) # 전량 매도

    def stop(self):
        """최적화 등 백테스트 종료 시 호출됨"""
        self.log(
            f"(Fast:{self.params.fast_period}, Slow:{self.params.slow_period}) "
            f"최종 자산 가치: {self.broker.getvalue():.2f}",
            doprint=True
        )
