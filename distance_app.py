import sys
import requests
import webbrowser
from math import radians, cos, sin, asin, sqrt
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QComboBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon


class NominatimSearchThread(QThread):
    """Nominatim API를 호출하는 스레드"""
    search_completed = pyqtSignal(list)  # 검색 결과 반환
    search_error = pyqtSignal(str)  # 에러 메시지 반환

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        try:
            url = "https://nominatim.openstreetmap.org/search"
            params = {
                "q": self.query,
                "format": "json",
                "limit": 5
            }
            headers = {
                "User-Agent": "DistanceApp/1.0"
            }
            response = requests.get(url, params=params, headers=headers, timeout=5)
            response.raise_for_status()
            results = response.json()

            if results:
                self.search_completed.emit(results)
            else:
                self.search_error.emit("검색 결과가 없습니다.")
        except Exception as e:
            self.search_error.emit(f"검색 오류: {str(e)}")


class DistanceApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.search_thread = None
        self.start_coords = None
        self.end_coords = None
        self.start_location = None
        self.end_location = None

    def initUI(self):
        """UI 초기화"""
        self.setWindowTitle("거리 측정 앱 - OpenStreetMap")
        self.setGeometry(100, 100, 800, 500)

        # 메인 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 레이아웃
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # 제목
        title = QLabel("거리 측정 앱")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)

        # 출발지 섹션
        start_layout = QHBoxLayout()
        start_label = QLabel("출발지:")
        start_label.setFixedWidth(80)
        self.start_input = QLineEdit()
        self.start_input.setPlaceholderText("예: 서울역, 광화문, 경주불국사")
        self.start_search_btn = QPushButton("검색")
        self.start_search_btn.clicked.connect(self.search_start_location)
        self.start_combo = QComboBox()
        self.start_combo.currentIndexChanged.connect(self.on_start_selection_changed)
        start_layout.addWidget(start_label)
        start_layout.addWidget(self.start_input)
        start_layout.addWidget(self.start_search_btn)
        main_layout.addLayout(start_layout)

        # 출발지 검색 결과 콤보박스
        self.start_combo.setVisible(False)
        start_combo_layout = QHBoxLayout()
        start_combo_label = QLabel("검색 결과:")
        start_combo_label.setFixedWidth(80)
        start_combo_layout.addWidget(start_combo_label)
        start_combo_layout.addWidget(self.start_combo)
        start_combo_layout.addStretch()
        main_layout.addLayout(start_combo_layout)

        # 도착지 섹션
        end_layout = QHBoxLayout()
        end_label = QLabel("도착지:")
        end_label.setFixedWidth(80)
        self.end_input = QLineEdit()
        self.end_input.setPlaceholderText("예: 인천공항, 남산타워, 제주도")
        self.end_search_btn = QPushButton("검색")
        self.end_search_btn.clicked.connect(self.search_end_location)
        self.end_combo = QComboBox()
        self.end_combo.currentIndexChanged.connect(self.on_end_selection_changed)
        end_layout.addWidget(end_label)
        end_layout.addWidget(self.end_input)
        end_layout.addWidget(self.end_search_btn)
        main_layout.addLayout(end_layout)

        # 도착지 검색 결과 콤보박스
        self.end_combo.setVisible(False)
        end_combo_layout = QHBoxLayout()
        end_combo_label = QLabel("검색 결과:")
        end_combo_label.setFixedWidth(80)
        end_combo_layout.addWidget(end_combo_label)
        end_combo_layout.addWidget(self.end_combo)
        end_combo_layout.addStretch()
        main_layout.addLayout(end_combo_layout)

        # 거리 계산 버튼
        button_layout = QHBoxLayout()
        self.calculate_btn = QPushButton("거리 계산")
        self.calculate_btn.clicked.connect(self.calculate_distance)
        self.calculate_btn.setFixedWidth(150)
        button_layout.addWidget(self.calculate_btn)
        button_layout.addStretch()
        main_layout.addLayout(button_layout)

        # 결과 표시
        main_layout.addSpacing(20)
        self.result_label = QLabel("")
        result_font = QFont()
        result_font.setPointSize(14)
        result_font.setBold(True)
        self.result_label.setFont(result_font)
        self.result_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.result_label)

        # 지도 보기 버튼
        self.map_button = QPushButton("🗺️ 지도에서 보기")
        self.map_button.clicked.connect(self.open_map)
        self.map_button.setFixedWidth(200)
        self.map_button.setVisible(False)
        map_layout = QHBoxLayout()
        map_layout.addStretch()
        map_layout.addWidget(self.map_button)
        map_layout.addStretch()
        main_layout.addLayout(map_layout)

        # 초기화 버튼
        reset_btn = QPushButton("초기화")
        reset_btn.clicked.connect(self.reset_app)
        reset_btn.setFixedWidth(100)
        reset_layout = QHBoxLayout()
        reset_layout.addStretch()
        reset_layout.addWidget(reset_btn)
        main_layout.addLayout(reset_layout)

        main_layout.addStretch()
        central_widget.setLayout(main_layout)

    def search_start_location(self):
        """출발지 검색"""
        query = self.start_input.text().strip()
        if not query:
            QMessageBox.warning(self, "경고", "출발지를 입력해주세요.")
            return
        self.start_search_btn.setEnabled(False)
        self.start_search_btn.setText("검색 중...")
        self.search_location_nominatim(query, "start")

    def search_end_location(self):
        """도착지 검색"""
        query = self.end_input.text().strip()
        if not query:
            QMessageBox.warning(self, "경고", "도착지를 입력해주세요.")
            return
        self.end_search_btn.setEnabled(False)
        self.end_search_btn.setText("검색 중...")
        self.search_location_nominatim(query, "end")

    def search_location_nominatim(self, query, location_type):
        """Nominatim API로 위치 검색"""
        self.search_thread = NominatimSearchThread(query)
        self.search_thread.search_completed.connect(
            lambda results: self.on_search_completed(results, location_type)
        )
        self.search_thread.search_error.connect(self.on_search_error)
        self.search_thread.start()

    def on_search_completed(self, results, location_type):
        """검색 완료 처리"""
        if location_type == "start":
            self.start_search_btn.setEnabled(True)
            self.start_search_btn.setText("검색")
            self.start_combo.clear()
            self.start_combo.setVisible(True)
            for result in results:
                display_text = f"{result.get('name', '')} ({result.get('display_name', '')})"
                self.start_combo.addItem(
                    display_text,
                    (float(result['lat']), float(result['lon']))
                )
        else:
            self.end_search_btn.setEnabled(True)
            self.end_search_btn.setText("검색")
            self.end_combo.clear()
            self.end_combo.setVisible(True)
            for result in results:
                display_text = f"{result.get('name', '')} ({result.get('display_name', '')})"
                self.end_combo.addItem(
                    display_text,
                    (float(result['lat']), float(result['lon']))
                )

    def on_search_error(self, error_message):
        """검색 오류 처리"""
        if self.start_search_btn.text() == "검색 중...":
            self.start_search_btn.setEnabled(True)
            self.start_search_btn.setText("검색")
        else:
            self.end_search_btn.setEnabled(True)
            self.end_search_btn.setText("검색")
        QMessageBox.critical(self, "검색 오류", error_message)

    def on_start_selection_changed(self):
        """출발지 선택 변경"""
        if self.start_combo.currentIndex() >= 0:
            self.start_coords = self.start_combo.currentData()
            self.start_location = self.start_combo.currentText()

    def on_end_selection_changed(self):
        """도착지 선택 변경"""
        if self.end_combo.currentIndex() >= 0:
            self.end_coords = self.end_combo.currentData()
            self.end_location = self.end_combo.currentText()

    def haversine_distance(self, lat1, lon1, lat2, lon2):
        """
        두 좌표 사이의 거리를 Haversine 공식으로 계산 (km 단위)
        """
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        km = 6371 * c
        return km

    def calculate_distance(self):
        """거리 계산"""
        if not self.start_coords:
            QMessageBox.warning(self, "경고", "출발지를 선택해주세요.")
            return
        if not self.end_coords:
            QMessageBox.warning(self, "경고", "도착지를 선택해주세요.")
            return

        # 거리 계산
        distance = self.haversine_distance(
            self.start_coords[0], self.start_coords[1],
            self.end_coords[0], self.end_coords[1]
        )

        # 결과 표시
        self.result_label.setText(f"총 거리: {distance:.2f} km")
        self.map_button.setVisible(True)

    def open_map(self):
        """지도에서 보기"""
        if not self.start_coords or not self.end_coords:
            return

        # OpenStreetMap에서 경로 보기
        # 형식: https://www.openstreetmap.org/directions?engine=osrm_car&route=lat1,lon1;lat2,lon2
        url = (
            f"https://www.openstreetmap.org/directions?"
            f"engine=osrm_car&route={self.start_coords[0]},{self.start_coords[1]};"
            f"{self.end_coords[0]},{self.end_coords[1]}"
        )
        webbrowser.open(url)

    def reset_app(self):
        """앱 초기화"""
        self.start_input.clear()
        self.end_input.clear()
        self.start_combo.clear()
        self.end_combo.clear()
        self.start_combo.setVisible(False)
        self.end_combo.setVisible(False)
        self.result_label.setText("")
        self.map_button.setVisible(False)
        self.start_coords = None
        self.end_coords = None
        self.start_location = None
        self.end_location = None


def main():
    app = QApplication(sys.argv)
    window = DistanceApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
