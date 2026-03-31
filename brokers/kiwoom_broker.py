import backtrader as bt
from datetime import datetime
import time

class KiwoomBroker(bt.BrokerBase):
    """
    키움증권 OpenAPI 연동을 위한 Custom Broker
    """
    params = (
        ('api_key', None),
        ('api_secret', None),
        ('account_no', None),
    )

    def __init__(self, **kwargs):
        super(KiwoomBroker, self).__init__()
        
        # 키움 API 연결 초기화
        # PyQt5의 QApplication이 메인 쓰레드에 띄워져 있어야 하므로, main.py에서 전달받거나 여기서 초기화합니다.
        # 이 예시에서는 kiwoom_api.core의 싱글톤 인스턴스를 사용한다고 가정합니다.
        
        self.startingcash = kwargs.get('cash', 1000000.0)
        self.cash = self.startingcash
        self.value = self.startingcash
        
        self.orders = {}
        self.positions = {}
        
        # 실제 환경에서는 KiwoomCore 인스턴스를 통해 로그인
        self._login()
        self._sync_account()

    def _login(self):
        from kiwoom_api.core import KiwoomCore
        self.kiwoom = KiwoomCore()
        # 주의: 32bit 환경이 아닐 경우 이 시점에 에러가 발생합니다.
        # self.kiwoom.comm_connect() # 주석 해제 시 실제 로그인 창 팝업

    def _sync_account(self):
        """실제 계좌 잔고 및 포지션 동기화"""
        pass

    def getcash(self):
        return self.cash

    def getvalue(self, datas=None):
        return self.value

    def getposition(self, data, clone=True):
        return self.positions.get(data._name, bt.Position())

    def submit(self, order):
        order.submit(self)
        self.orders[order.ref] = order
        print(f"[KiwoomBroker] 주문 전송: {order.data._name} - {'Buy' if order.isbuy() else 'Sell'} {order.size}")
        # TODO: self.kiwoom.dynamicCall("SendOrder", ...) 실제 키움 API 주문 연동
        return order

    def cancel(self, order):
        if order.ref in self.orders and order.status == bt.Order.Submitted:
            order.cancel()
            print(f"[KiwoomBroker] 주문 취소: {order.data._name}")

    def buy(self, caller, data, size, price=None, plimit=None,
            exectype=None, valid=None, tradeid=0, oco=None,
            trailamount=None, trailpercent=None,
            **kwargs):
        """매수 주문 생성 (Backtrader 내부 규격에 맞게 변환)"""
        order = bt.OrderData(
            owner=caller, data=data, size=size, price=price,
            plimit=plimit, exectype=exectype, valid=valid,
            tradeid=tradeid, oco=oco, trailamount=trailamount,
            trailpercent=trailpercent, **kwargs
        )
        return self.submit(order)

    def sell(self, caller, data, size, price=None, plimit=None,
             exectype=None, valid=None, tradeid=0, oco=None,
             trailamount=None, trailpercent=None,
             **kwargs):
        """매도 주문 생성 (Backtrader 내부 규격에 맞게 변환)"""
        order = bt.OrderData(
            owner=caller, data=data, size=size, price=price,
            plimit=plimit, exectype=exectype, valid=valid,
            tradeid=tradeid, oco=oco, trailamount=trailamount,
            trailpercent=trailpercent, **kwargs
        )
        return self.submit(order)
