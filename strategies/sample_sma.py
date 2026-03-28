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
        
        # 데이터 피드가 여러 개일 경우 0번째(첫 번째) 피드만 사용하도록 가정합니다.
        # 다중 종목 로직 구현 시 수정될 수 있습니다.
        data = self.datas[0]
        
        # 지표(Indicators) 설정
        self.sma_fast = bt.indicators.SimpleMovingAverage(data.close, period=self.params.fast_period)
        self.sma_slow = bt.indicators.SimpleMovingAverage(data.close, period=self.params.slow_period)

        # Crossover 신호 (1: 상향 돌파, -1: 하향 돌파, 0: 교차 없음)
        self.crossover = bt.indicators.CrossOver(self.sma_fast, self.sma_slow)

    def next(self):
        """매 바(Bar/Day)마다 호출되는 메인 로직"""
        # 현재 처리 중인 주문이 있다면 다른 행동 금지
        if self.order:
            return

        # 아직 포지션이 없다면 (매수 전)
        if not self.position:
            # 골든크로스 발생 (단기 > 장기 돌파)
            if self.crossover[0] > 0:
                self.log(f"골든크로스 매수 신호 발생 (가격 {self.data.close[0]:.2f})")
                # 시장가(Market Price)로 매수 주문 (보유 현금의 100% 비중으로 매수하려면 sizer 사용)
                # 여기서는 단순화를 위해 현금 비중 95%로 매수
                self.order = self.buy(size=self.broker.getcash() * 0.95 / self.data.close[0])
                
        # 이미 포지션이 있다면 (매수 후 보유 중)
        else:
            # 데드크로스 발생 (단기 < 장기 하향이탈)
            if self.crossover[0] < 0:
                self.log(f"데드크로스 매도 신호 발생 (가격 {self.data.close[0]:.2f})")
                self.order = self.sell(size=self.position.size) # 전량 매도

    def stop(self):
        """최적화 등 백테스트 종료 시 호출됨"""
        self.log(
            f"(Fast:{self.params.fast_period}, Slow:{self.params.slow_period}) "
            f"최종 자산 가치: {self.broker.getvalue():.2f}",
            doprint=True
        )
