import backtrader as bt
from datetime import datetime

class BaseStrategy(bt.Strategy):
    """
    모든 매매 전략의 기본이 되는 클래스.
    공통된 주문 로깅 및 상태 관리 로직을 제공합니다.
    """
    params = (
        ('printlog', True),
    )

    def __init__(self):
        self.order = None
        self.buyprice = None
        self.buycomm = None

    def log(self, txt, dt=None, doprint=False):
        """로깅 함수"""
        if self.params.printlog or doprint:
            dt = dt or self.datas[0].datetime.date(0)
            print(f"[{dt.isoformat()}] {txt}")

    def notify_order(self, order):
        """주문 상태 변경 시 호출"""
        if order.status in [order.Submitted, order.Accepted]:
            # 주문 제출/수락은 아무 작업 안함
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    f"매수 체결: 가격 {order.executed.price:.2f}, "
                    f"수량 {order.executed.size}, "
                    f"금액 {order.executed.value:.2f}, "
                    f"수수료 {order.executed.comm:.2f}"
                )
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            elif order.issell():
                self.log(
                    f"매도 체결: 가격 {order.executed.price:.2f}, "
                    f"수량 {order.executed.size}, "
                    f"금액 {order.executed.value:.2f}, "
                    f"수수료 {order.executed.comm:.2f}"
                )

            self.bar_executed = len(self)

        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log(f"주문 거절/취소/증거금 부족. (Status: {order.getstatusname()})")

        self.order = None

    def notify_trade(self, trade):
        """매매(트레이드)가 종료(청산)되었을 때 호출"""
        if not trade.isclosed:
            return

        self.log(f"거래 종료: 순수익 {trade.pnl:.2f}, 순수익(수수료 차감) {trade.pnlcomm:.2f}")

    def stop(self):
        """백테스트 종료 시 호출 (최적화 모드에서 최종 결과 출력에 사용)"""
        pass
