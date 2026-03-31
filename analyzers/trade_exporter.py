import backtrader as bt
import pandas as pd
from datetime import datetime
import os

class TradeLogExporter(bt.Analyzer):
    """
    모든 거래(Trade)의 진입, 청산, 가격, 수량, 손익(PnL) 등을
    기록하고 백테스트 종료 시 CSV 파일로 추출하는 분석기.
    """
    params = (
        ('filepath', 'data/trade_log.csv'),
    )

    def __init__(self):
        super().__init__()
        self.trades = []
        self.total_pnl = 0

    def notify_trade(self, trade):
        # 거래가 완전히 종료(청산)되었을 때만 기록
        if trade.isclosed:
            # 진입 시간, 가격, 수량
            entry_date = bt.num2date(trade.dtopen).date()
            entry_price = trade.price
            
            # 청산 시간, 가격, 수량
            exit_date = bt.num2date(trade.dtclose).date()
            exit_price = trade.history[0].event.price if trade.history else None
            
            size = trade.size
            pnl = trade.pnl
            pnlcomm = trade.pnlcomm  # 수수료 차감 후 손익
            comm = trade.commission
            
            self.total_pnl += pnlcomm

            self.trades.append({
                'Symbol': trade.data._name, # 데이터 로더에서 설정한 name(티커)
                'Entry Date': entry_date,
                'Exit Date': exit_date,
                'Direction': 'Long' if size > 0 else 'Short', # 주식은 보통 Long
                'Size': abs(size),
                'Entry Price': entry_price,
                'Exit Price': exit_price,
                'PnL': pnl,
                'Commission': comm,
                'Net PnL': pnlcomm,
                'Cumulative PnL': self.total_pnl
            })

    def stop(self):
        """백테스트 완료 시 호출되어 CSV로 저장"""
        if self.trades:
            df = pd.DataFrame(self.trades)
            # 디렉토리 존재 확인
            os.makedirs(os.path.dirname(self.params.filepath), exist_ok=True)
            df.to_csv(self.params.filepath, index=False)
            print(f"[{self.__class__.__name__}] 거래 내역이 성공적으로 추출되었습니다: {self.params.filepath}")
        else:
            print(f"[{self.__class__.__name__}] 기록된 거래 내역이 없습니다.")

    def get_analysis(self):
        # Analyzer 필수 메서드
        return {"trades_exported": len(self.trades), "filepath": self.params.filepath}
