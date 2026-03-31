import os
import json
import matplotlib
import argparse

import backtrader as bt
from data_loader import DataLoader
from strategies import STRATEGY_REGISTRY
from analyzers.trade_exporter import TradeLogExporter
from utils.performance import PerformanceAnalyzer
from brokers.kiwoom_broker import KiwoomBroker

def run_backtest(targets, start_date, end_date, initial_cash=100000.0, strategy_config=None, optimize=False, live=False):
    # 백트레이더 엔진(Cerebro) 초기화
    cerebro = bt.Cerebro(stdstats=False) # 기본 통계(broker, trade, buy/sell)를 제거하고 커스텀으로 설정
    cerebro.addobserver(bt.observers.Broker)
    cerebro.addobserver(bt.observers.Trades)
    cerebro.addobserver(bt.observers.BuySell)

    # 1. 브로커 설정 (라이브 vs 백테스트)
    if live:
        print("\n[!!! 주의 !!!] 라이브 트레이딩 모드로 시작합니다. 실제 계좌와 연결됩니다.")
        # TODO: config.json 에서 API 키 등을 읽어오도록 수정 필요
        broker = KiwoomBroker(api_key="YOUR_API_KEY", api_secret="YOUR_SECRET", account_no="12345678", cash=initial_cash)
        cerebro.setbroker(broker)
    else:
        cerebro.broker.setcash(initial_cash)
        cerebro.broker.setcommission(commission=0.001)  # 수수료율 0.1%

    # 2. 데이터 로드 및 피드 추가
    loader = DataLoader()
    data_feeds = loader.get_data(targets, start_date, end_date, live=live)
    for ticker, data in data_feeds.items():
        cerebro.adddata(data)

    # 3. 전략 설정 및 분석기(Analyzer) 추가
    strategy_name = strategy_config.get("name", "SMACrossStrategy") if strategy_config else "SMACrossStrategy"
    strategy_params = strategy_config.get("params", {}) if strategy_config else {}
    
    StrategyClass = STRATEGY_REGISTRY.get(strategy_name)
    if not StrategyClass:
        raise ValueError(f"전략 '{strategy_name}'을(를) 찾을 수 없습니다. STRATEGY_REGISTRY에 등록되어 있는지 확인하세요.")

    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trade")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe", riskfreerate=0.0, timeframe=bt.TimeFrame.Days)
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(TradeLogExporter, _name="trade_exporter")

    if optimize:
        # 최적화 모드 (Grid Search)
        print(f"\n[{strategy_name} 최적화 모드 실행 중...]")
        # 주의: 최적화를 위해서는 strategy_params에 리스트나 range 객체가 전달되어야 합니다.
        cerebro.optstrategy(
            StrategyClass,
            printlog=False,
            **strategy_params
        )
        
        # 최적화 실행 (병렬 처리 가능: maxcpus 옵션)
        results = cerebro.run(maxcpus=1) # 윈도우/맥 호환성을 위해 1로 시작. 필요시 코어 수만큼 설정
        
        # 최적화 결과는 수십 개의 전략 객체들의 리스트 형태로 반환됨
        print("\n[최적화 완료. 최상위 결과 분석 필요]")
        
    else:
        # 일반 모드 (단일 파라미터 백테스트)
        cerebro.addstrategy(StrategyClass, **strategy_params)
        
        print(f"\n[단일 백테스트 시작 ({strategy_name}) - 초기 자산: {cerebro.broker.getvalue():,.2f}]")
        results = cerebro.run()
        strat = results[0]  # 첫 번째(유일한) 전략 객체
        
        print(f"[단일 백테스트 종료 - 최종 자산: {cerebro.broker.getvalue():,.2f}]")
        
        # 4. 성과 분석 리포트 출력 (백테스트 시에만)
        if not live:
            PerformanceAnalyzer.print_report(strat, initial_cash)
            
        # 5. 차트 시각화
        print("\n[차트를 생성합니다...]")
        
        # 폰트 깨짐 방지를 위한 폰트 설정 (Windows 기준)
        if os.name == 'nt':
            matplotlib.rc('font', family='Malgun Gothic')
        elif os.name == 'posix':
            matplotlib.rc('font', family='AppleGothic')
        matplotlib.rcParams['axes.unicode_minus'] = False
            
        cerebro.plot(style='candlestick', volume=False)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="백테스트 및 라이브 트레이딩 엔진")
    parser.add_argument("--live", action="store_true", help="라이브 트레이딩 모드 활성화")
    args = parser.parse_args()

    # 기본값
    TARGET_TICKERS = [{"name": "AAPL", "ticker": "AAPL"}]
    START_DATE = "2020-01-01"
    END_DATE = "2023-12-31"
    INITIAL_CASH = 100000.0
    STRATEGY_CONFIG = {"name": "SMACrossStrategy", "params": {"fast_period": 10, "slow_period": 50}}

    config_file = "config.json"
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            try:
                config = json.load(f)
                # target or targets를 모두 지원
                TARGET_TICKERS = config.get("targets", config.get("target", TARGET_TICKERS))
                START_DATE = config.get("start", START_DATE)
                END_DATE = config.get("end", END_DATE)
                INITIAL_CASH = config.get("initial_cash", INITIAL_CASH)
                STRATEGY_CONFIG = config.get("strategy", STRATEGY_CONFIG)
                
                print(f"[설정 로드 완료]")
                print(f"- Targets: {TARGET_TICKERS}")
                print(f"- Period: {START_DATE} ~ {END_DATE}")
                print(f"- Strategy: {STRATEGY_CONFIG['name']}")
                print(f"- Initial Cash: {INITIAL_CASH}")
            except json.JSONDecodeError:
                print(f"[{config_file} 파일 파싱 오류. 기본값을 사용합니다.]")
    else:
        print(f"[{config_file} 파일이 없습니다. 기본값을 사용합니다.]")
    
    # 1. 일반 백테스트/라이브 실행
    run_backtest(TARGET_TICKERS, START_DATE, END_DATE, initial_cash=INITIAL_CASH, strategy_config=STRATEGY_CONFIG, optimize=False, live=args.live)
    
    # 2. 최적화 테스트 (주석 해제 시 실행 가능)
    # run_backtest(TARGET_TICKERS, START_DATE, END_DATE, initial_cash=INITIAL_CASH, strategy_config=STRATEGY_CONFIG, optimize=True)
