import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QTextEdit, QLabel, QFileDialog, QCheckBox, 
                             QComboBox, QGridLayout, QGroupBox, QDoubleSpinBox, QSlider)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette
from datetime import datetime
from comparison_manager import ComparisonManager

class ComparisonWorker(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, manager, params):
        super().__init__()
        self.manager = manager
        self.params = params

    def run(self):
        self.manager.log_callback = self.progress.emit
        try:
            self.manager.run_comparison(
                self.params['path'],
                self.params['ik_flag'],
                self.params['pic_flag'],
                self.params['threshold'],
                self.params['mode'],
                self.params['multi_thread'],
                self.params['active_algs'],
                self.params['weights']
            )
        except Exception as e:
            self.progress.emit(f"运行时出错: {e}")
        self.finished.emit()

class SimilarityApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("本地作业查重系统")
        self.resize(1000, 850)
        self.manager = ComparisonManager()
        self.setup_styles()
        self.init_ui()

    def setup_styles(self):
        # Modern dark-ish theme / Blue accent
        self.setStyleSheet("""
            QMainWindow { background-color: #f5f6fa; }
            QGroupBox { 
                font-weight: bold; 
                border: 2px solid #dcdde1; 
                border-radius: 8px; 
                margin-top: 12px; 
                padding-top: 12px;
                background-color: white;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; color: #2f3542; }
            QPushButton#startBtn {
                background-color: #2ed573;
                color: white;
                border-radius: 6px;
                font-size: 16px;
                padding: 10px;
            }
            QPushButton#startBtn:hover { background-color: #26af5c; }
            QPushButton#startBtn:disabled { background-color: #a4b0be; }
            QPushButton#pathBtn {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4834d4, stop:1 #686de0);
                color: white;
                border: none;
                border-radius: 5px;
                padding: 5px 15px;
                font-weight: bold;
            }
            QPushButton#pathBtn:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #686de0, stop:1 #4834d4);
            }
            QPushButton#pathBtn:pressed {
                background-color: #4834d4;
                padding-top: 7px;
                padding-left: 17px;
            }
            QTextEdit#logArea {
                background-color: #2f3542;
                color: #ffffff;
                border-radius: 8px;
                padding: 10px;
            }
            QLabel { color: #2f3542; }
        """)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QLabel("文档查重分析控制台")
        header.setFont(QFont("PingFang SC", 20, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(header)

        # Log Area
        self.log_area = QTextEdit()
        self.log_area.setObjectName("logArea")
        self.log_area.setReadOnly(True)
        self.log_area.setFont(QFont("Menlo", 11))
        main_layout.addWidget(self.log_area, stretch=1)

        # --- Settings Panel ---
        settings_layout = QHBoxLayout()
        
        # Left side: Path and Basic mode
        left_panel = QVBoxLayout()
        
        path_group = QGroupBox("路径设置")
        path_grid = QGridLayout()
        self.path_input = QTextEdit()
        self.path_input.setMaximumHeight(35)
        self.path_input.setReadOnly(True)
        self.path_input.setPlaceholderText("请选择文件夹...")
        path_btn = QPushButton("浏览...")
        path_btn.setObjectName("pathBtn")
        path_btn.clicked.connect(self.select_path)
        path_grid.addWidget(self.path_input, 0, 0)
        path_grid.addWidget(path_btn, 0, 1)
        path_group.setLayout(path_grid)
        left_panel.addWidget(path_group)

        mode_group = QGroupBox("查重配置")
        mode_grid = QGridLayout()
        
        mode_grid.addWidget(QLabel("查重模式:"), 0, 0)
        self.mode_box = QComboBox()
        self.mode_box.addItems(["模式1两两比较", "模式2今年与往年"])
        mode_grid.addWidget(self.mode_box, 0, 1)

        mode_grid.addWidget(QLabel("相似阈值:"), 1, 0)
        self.threshold_box = QComboBox()
        self.threshold_box.addItems(["10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "95%"])
        self.threshold_box.setCurrentText("60%")
        mode_grid.addWidget(self.threshold_box, 1, 1)

        mode_grid.addWidget(QLabel("计算线程:"), 2, 0)
        self.thread_box = QComboBox()
        self.thread_box.addItems(["单线程", "多线程"])
        self.thread_box.setCurrentText("多线程")
        mode_grid.addWidget(self.thread_box, 2, 1)

        self.ik_cb = QCheckBox("智能中文分词 (Jieba)")
        self.ik_cb.setChecked(True)
        mode_grid.addWidget(self.ik_cb, 3, 0, 1, 2)
        
        mode_group.setLayout(mode_grid)
        left_panel.addWidget(mode_group)
        settings_layout.addLayout(left_panel, stretch=2)

        # Right side: Advanced Weights
        weight_group = QGroupBox("算法权重配置")
        weight_grid = QGridLayout()
        
        self.weights = {}
        methods = [
            ("余弦相似度 (Cosine)", "cos", 40),
            ("Jaccard 相似度", "jac", 20),
            ("SimHash 指纹", "simhash", 20),
            ("N-Gram 结构层", "ngram", 10),
            ("图片指纹 (PHash)", "pic", 10)
        ]
        
        for i, (label, key, default) in enumerate(methods):
            cb = QCheckBox(label)
            cb.setChecked(True) if key in ['cos', 'jac'] else cb.setChecked(False)
            weight_grid.addWidget(cb, i, 0)
            
            spin = QDoubleSpinBox()
            spin.setRange(0, 100)
            spin.setDecimals(0)
            spin.setValue(default)
            spin.setSuffix("%")
            weight_grid.addWidget(spin, i, 1)
            self.weights[key] = (cb, spin)
            
        weight_group.setLayout(weight_grid)
        settings_layout.addWidget(weight_group, stretch=1)
        
        main_layout.addLayout(settings_layout)

        # Start Button
        self.start_btn = QPushButton("开始深度查重分析")
        self.start_btn.setObjectName("startBtn")
        self.start_btn.setFont(QFont("PingFang SC", 14, QFont.Bold))
        self.start_btn.setMinimumHeight(60)
        self.start_btn.clicked.connect(self.start_comparison)
        main_layout.addWidget(self.start_btn)

    def select_path(self):
        path = QFileDialog.getExistingDirectory(self, "选择作业文件夹")
        if path:
            self.path_input.setText(path)

    def append_log(self, text):
        # Reset to default first (White, Normal)
        self.log_area.setTextColor(QColor("#ffffff"))
        self.log_area.setFontWeight(QFont.Normal)
        
        # Identification logic
        is_error = "[错误]" in text or "Error" in text
        is_warning = "警告:" in text or "Warning" in text or "(大小: 0 字符)" in text
        
        if is_error:
            self.log_area.setTextColor(QColor("#ff4757"))
            self.log_area.setFontWeight(QFont.Bold)
        elif is_warning:
            self.log_area.setTextColor(QColor("#ffa502"))
            self.log_area.setFontWeight(QFont.Bold)
            
        self.log_area.append(text)
        
        # Always move to end
        self.log_area.moveCursor(self.log_area.textCursor().End)
        # Final reset for safety (affects next append if defaults are used)
        self.log_area.setTextColor(QColor("#ffffff"))
        self.log_area.setFontWeight(QFont.Normal)

    def start_comparison(self):
        root_path = self.path_input.toPlainText()
        if not root_path:
            self.append_log("[错误] 请先选择查重路径！")
            return

        threshold = float(self.threshold_box.currentText().strip('%')) / 100.0
        
        # Collect weights and active algorithms
        active_algs = []
        raw_weights = {}
        for k, (cb, spin) in self.weights.items():
            if cb.isChecked():
                active_algs.append(k)
                raw_weights[k] = spin.value()
                
        if not active_algs:
            self.append_log("[错误] 请至少勾选一种文本查重算法！")
            return
        
        total_active_weight = sum(raw_weights.values())
        if total_active_weight == 0:
            self.append_log("[错误] 已勾选算法的权重总和不能为0！")
            return
        
        params = {
            'path': root_path,
            'ik_flag': self.ik_cb.isChecked(),
            'pic_flag': 'pic' in active_algs,
            'threshold': threshold,
            'mode': self.mode_box.currentText(),
            'multi_thread': self.thread_box.currentText() == "多线程",
            'weights': raw_weights,
            'active_algs': active_algs
        }

        self.start_btn.setEnabled(False)
        self.log_area.clear()
        self.append_log(f"--- 系统启动于 {datetime.now().strftime('%H:%M:%S')} ---")
        
        self.worker = ComparisonWorker(self.manager, params)
        self.worker.progress.connect(self.append_log)
        self.worker.finished.connect(lambda: self.start_btn.setEnabled(True))
        self.worker.start()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimilarityApp()
    window.show()
    sys.exit(app.exec_())
