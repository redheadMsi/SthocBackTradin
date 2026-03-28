import os
import json
import matplotlib

import backtrader as bt
from data_loader import DataLoader
from strategies.sample_sma import SMACrossStrategy
from analyzers.trade_exporter import TradeLogExporter
from utils.performance import PerformanceAnalyzer

def run_backtest(tickers, start_date, end_date, initial_cash=100000.0, optimize=False):
    # 백트레이더 엔진(Cerebro) 초기화
    cerebro = bt.Cerebro(stdstats=False) # 기본 통계(broker, trade, buy/sell)를 제거하고 커스텀으로 설정
    cerebro.addobserver(bt.observers.Broker)
    cerebro.addobserver(bt.observers.Trades)
    cerebro.addobserver(bt.observers.BuySell)

    # 1. 데이터 로드 및 피드 추가
    loader = DataLoader()
    data_feeds = loader.get_data(tickers, start_date, end_date)
    for ticker, data in data_feeds.items():
        cerebro.adddata(data)

    # 2. 브로커 설정 (초기 자본금, 수수료)
    cerebro.broker.setcash(initial_cash)
    cerebro.broker.setcommission(commission=0.001)  # 수수료율 0.1%

    # 3. 분석기(Analyzer) 추가
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trade")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe", riskfreerate=0.0, timeframe=bt.TimeFrame.Days)
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(TradeLogExporter, _name="trade_exporter")

    if optimize:
        # 최적화 모드 (Grid Search)
        print("\n[최적화 모드 실행 중...]")
        # 예를 들어 단기 이평선(fast)을 5부터 20까지 5단위로, 장기를 30부터 60까지 10단위로 테스트
        cerebro.optstrategy(
            SMACrossStrategy,
            fast_period=range(5, 21, 5),
            slow_period=range(30, 61, 10),
            printlog=False  # 최적화 시에는 개별 로그를 끄는 것이 콘솔을 덜 더럽힘
        )
        
        # 최적화 실행 (병렬 처리 가능: maxcpus 옵션)
        results = cerebro.run(maxcpus=1) # 윈도우/맥 호환성을 위해 1로 시작. 필요시 코어 수만큼 설정
        
        # 최적화 결과는 수십 개의 전략 객체들의 리스트 형태로 반환됨
        print("\n[최적화 완료. 최상위 결과 분석 필요]")
        
    else:
        # 일반 모드 (단일 파라미터 백테스트)
        cerebro.addstrategy(SMACrossStrategy, fast_period=10, slow_period=50)
        
        print(f"\n[단일 백테스트 시작 - 초기 자산: {cerebro.broker.getvalue():,.2f}]")
        results = cerebro.run()
        strat = results[0]  # 첫 번째(유일한) 전략 객체
        
        print(f"[단일 백테스트 종료 - 최종 자산: {cerebro.broker.getvalue():,.2f}]")
        
        # 4. 성과 분석 리포트 출력
        PerformanceAnalyzer.print_report(strat, initial_cash)
        
        # 5. 차트 시각화
        print("\n[차트를 생성합니다...]")
        cerebro.plot(style='candlestick', volume=False)

if __name__ == "__main__":
    # 기본값
    TARGET_TICKERS = ["AAPL"]
    START_DATE = "2020-01-01"
    END_DATE = "2023-12-31"
    INITIAL_CASH = 100000.0

    config_file = "config.json"
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            try:
                config = json.load(f)
                TARGET_TICKERS = config.get("target", TARGET_TICKERS)
                START_DATE = config.get("start", START_DATE)
                END_DATE = config.get("end", END_DATE)
                INITIAL_CASH = config.get("initial_cash", INITIAL_CASH)
                print(f"[설정 로드 완료] Target: {TARGET_TICKERS}, Start: {START_DATE}, End: {END_DATE}, Initial Cash: {INITIAL_CASH}")
            except json.JSONDecodeError:
                print(f"[{config_file} 파일 파싱 오류. 기본값을 사용합니다.]")
    else:
        print(f"[{config_file} 파일이 없습니다. 기본값을 사용합니다.]")
    
    # 1. 일반 백테스트 실행 및 차트 출력
    run_backtest(TARGET_TICKERS, START_DATE, END_DATE, initial_cash=INITIAL_CASH, optimize=False)
    
    # 2. 최적화 테스트 (주석 해제 시 실행 가능)
    # run_backtest(TARGET_TICKERS, START_DATE, END_DATE, initial_cash=INITIAL_CASH, optimize=True)
