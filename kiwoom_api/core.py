from PyQt5.QAxContainer import QAxWidget
from PyQt5.QtCore import QEventLoop
import time

class KiwoomCore(QAxWidget):
    """
    키움증권 OpenAPI 핵심 COM 객체를 래핑하는 싱글톤 클래스
    이벤트 루프와 콜백 시그널 처리를 담당합니다.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(KiwoomCore, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        
        # OpenAPI COM 객체 생성 (32bit 환경 필수)
        try:
            self.setControl("KHOPENAPI.KHOpenAPICtrl.1")
        except Exception as e:
            print(f"키움증권 OpenAPI 컨트롤 로드 실패. (반드시 32bit Python 환경이어야 합니다): {e}")

        # 이벤트 루프 초기화
        self.login_event_loop = QEventLoop()
        
        # 콜백 슬롯 등록
        self.OnEventConnect.connect(self._on_event_connect)
        self.OnReceiveTrData.connect(self._on_receive_tr_data)
        self.OnReceiveRealData.connect(self._on_receive_real_data)
        self.OnReceiveMsg.connect(self._on_receive_msg)
        self.OnReceiveChejanData.connect(self._on_receive_chejan_data)

        self.login_status = False
        self.account_number = ""

    def comm_connect(self):
        """로그인 창 띄우기 (자동/수동)"""
        self.dynamicCall("CommConnect()")
        self.login_event_loop.exec_()

    def _on_event_connect(self, err_code):
        """로그인 결과 이벤트"""
        if err_code == 0:
            print("키움 OpenAPI 로그인 성공!")
            self.login_status = True
            
            # 계좌 정보 가져오기
            account_list = self.dynamicCall("GetLoginInfo(QString)", "ACCNO")
            self.account_number = account_list.split(';')[0]
            print(f"사용 계좌: {self.account_number}")
        else:
            print(f"키움 OpenAPI 로그인 실패. 에러코드: {err_code}")
        
        self.login_event_loop.exit()

    def get_master_code_name(self, code):
        """종목코드 -> 종목명 변환"""
        return self.dynamicCall("GetMasterCodeName(QString)", code)

    # 이벤트 핸들러 스터브 (실제 데이터 처리용)
    def _on_receive_tr_data(self, screen_no, rqname, trcode, record_name, next_val,
                            data_len, err_code, msg1, msg2):
        pass

    def _on_receive_real_data(self, code, real_type, real_data):
        """실시간 데이터 수신 이벤트"""
        pass

    def _on_receive_msg(self, screen_no, rqname, trcode, msg):
        pass

    def _on_receive_chejan_data(self, gubun, item_cnt, fid_list):
        """체결/잔고 데이터 수신 이벤트"""
        pass
