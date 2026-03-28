import os
import yfinance as yf
import pandas as pd
import backtrader as bt
from typing import List, Union

class DataLoader:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def get_data(self, targets: Union[str, List[str], List[dict]], start_date: str, end_date: str) -> dict:
        """
        단일 또는 여러 종목의 데이터를 가져옵니다.
        """
        if isinstance(targets, str):
            targets = [{"name": targets, "ticker": targets}]
        elif isinstance(targets, list) and len(targets) > 0 and isinstance(targets[0], str):
            targets = [{"name": t, "ticker": t} for t in targets]

        data_feeds = {}
        for target in targets:
            name = target.get("name", target.get("ticker"))
            ticker = target.get("ticker")
            
            df = self._fetch_or_load(ticker, start_date, end_date)
            # pandas 데이터를 Backtrader 데이터 피드로 변환
            data = bt.feeds.PandasData(
                dataname=df,
                name=name, # 전략에서 data._name 으로 접근 가능
                datetime=-1, # -1은 인덱스를 datetime으로 사용함을 의미함
                open=0,
                high=1,
                low=2,
                close=3,
                volume=4,
                openinterest=-1 # 미결제약정 없음
            )
            data_feeds[ticker] = data
            
        return data_feeds

    def _fetch_or_load(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        로컬 캐시를 확인하고, 없거나 기간이 다르면 yfinance에서 다운로드합니다.
        (현재는 단순화를 위해 매번 지정된 기간으로 파일을 덮어쓰거나 캐시를 활용하는 기본 구조입니다.
         보다 정교한 캐싱은 향후 추가될 수 있습니다.)
        """
        filename = f"{ticker}_{start_date}_{end_date}.csv"
        filepath = os.path.join(self.data_dir, filename)

        if os.path.exists(filepath):
            print(f"[{ticker}] 캐시된 데이터 로드: {filepath}")
            # index_col=0 으로 날짜를 인덱스로 지정하고, parse_dates=True 로 datetime 객체로 변환
            df = pd.read_csv(filepath, index_col=0, parse_dates=True)
            return df
        
        print(f"[{ticker}] yfinance에서 데이터 다운로드 중... ({start_date} ~ {end_date})")
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if df.empty:
            raise ValueError(f"[{ticker}] 데이터를 가져오지 못했습니다. 종목 코드나 날짜를 확인하세요.")

        # 멀티인덱스 컬럼 문제 해결 (yfinance 버전에 따라)
        if isinstance(df.columns, pd.MultiIndex):
            # 'Price' 레벨 제거
            df.columns = df.columns.droplevel(1)
            
        # 결측치 처리 (전방 채우기)
        df = df.ffill()
        
        # 필요한 컬럼만 선택 및 정렬
        df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
        
        # 로컬에 저장 (캐싱)
        df.to_csv(filepath)
        print(f"[{ticker}] 데이터 캐싱 완료: {filepath}")
        
        return df

if __name__ == '__main__':
    # 테스트 코드
    loader = DataLoader()
    feeds = loader.get_data(["AAPL", "MSFT"], "2023-01-01", "2023-12-31")
    print(feeds)
