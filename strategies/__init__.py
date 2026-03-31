from .sample_sma import SMACrossStrategy

# 새로운 전략을 추가할 때마다 이곳에 임포트하고 STRATEGY_REGISTRY에 등록합니다.
# 예: from .my_rsi_strategy import MyRSIStrategy

STRATEGY_REGISTRY = {
    "SMACrossStrategy": SMACrossStrategy,
    # "MyRSIStrategy": MyRSIStrategy
}