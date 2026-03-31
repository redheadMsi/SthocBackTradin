import backtrader as bt
from tabulate import tabulate
from typing import Dict, Any

class PerformanceAnalyzer:
    """
    백테스트가 완료된 Cerebro 인스턴스에서 성과 지표(MDD, Sharpe, CAGR 등)를
    추출하고 콘솔에 보기 좋게 출력하는 유틸리티 클래스.
    """
    
    @staticmethod
    def print_report(strat: bt.Strategy, initial_value: float):
        """
        단일 전략의 성과를 분석하고 리포트를 출력합니다.
        strat 파라미터는 cerebro.run()[0] 에서 반환된 객체입니다.
        """
        # 자산 가치 변화
        final_value = strat.broker.getvalue()
        total_return = ((final_value / initial_value) - 1.0) * 100

        # 백트레이더 내장 분석기에서 데이터 가져오기
        analyzers = strat.analyzers
        
        # Drawdown (최대 낙폭)
        dd_data = analyzers.drawdown.get_analysis()
        mdd = dd_data.max.drawdown if 'max' in dd_data else 0.0
        
        # Sharpe Ratio (샤프 지수)
        sharpe_data = analyzers.sharpe.get_analysis()
        sharpe = sharpe_data['sharperatio'] if 'sharperatio' in sharpe_data else 0.0

        # 연평균 수익률 (CAGR) -> Returns 분석기 필요
        returns_data = analyzers.returns.get_analysis()
        # backtrader의 returns 분석기는 기본적으로 연환산(annualized) 수익률을 제공함
        cagr = returns_data['rnorm100'] if 'rnorm100' in returns_data else 0.0
        
        # 거래 통계 (Trade Analyzer)
        trade_data = analyzers.trade.get_analysis()
        total_closed = trade_data.total.closed if 'total' in trade_data else 0
        won = trade_data.won.total if 'won' in trade_data else 0
        lost = trade_data.lost.total if 'lost' in trade_data else 0
        win_rate = (won / total_closed * 100) if total_closed > 0 else 0.0
        
        # 표 형태로 깔끔하게 출력
        print("\n" + "="*50)
        print(f"[ 백테스트 성과 요약 리포트 (초기자본: {initial_value:,.2f}) ]")
        print("="*50)
        
        table = [
            ["최종 자산 가치", f"{final_value:,.2f}"],
            ["총 누적 수익률(%)", f"{total_return:.2f}%"],
            ["연평균 수익률(CAGR)", f"{cagr:.2f}%"],
            ["최대 낙폭(MDD)", f"-{mdd:.2f}%"],
            ["샤프 지수(Sharpe)", f"{sharpe:.2f}" if sharpe is not None else "N/A"],
            ["총 거래 횟수(청산기준)", f"{total_closed} 회"],
            ["승 / 패", f"{won} 승 / {lost} 패"],
            ["승률", f"{win_rate:.2f}%"]
        ]
        
        # tabulate가 없다면 기본 출력으로 대체
        try:
            from tabulate import tabulate
            print(tabulate(table, headers=["지표", "결과"], tablefmt="grid"))
        except ImportError:
            for row in table:
                print(f"- {row[0]}: {row[1]}")
        print("="*50 + "\n")
