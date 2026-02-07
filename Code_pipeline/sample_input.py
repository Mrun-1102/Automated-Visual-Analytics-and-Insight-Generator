import os
import time
from datetime import datetime


def read_file(path):
    if not os.path.exists(path):
        raise FileNotFoundError("File not found")

    with open(path, "r") as f:
        return f.readlines()


def count_words(lines):
    word_count = 0
    for line in lines:
        words = line.split()
        word_count += len(words)
    return word_count


def log_result(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


class FileAnalyzer:
    def __init__(self, file_path):
        self.file_path = file_path
        self.lines = []

    def load(self):
        self.lines = read_file(self.file_path)

    def analyze(self):
        if not self.lines:
            self.load()

        total_words = count_words(self.lines)
        log_result(f"Total words: {total_words}")
        return total_words


class ReportGenerator:
    def __init__(self, analyzer: FileAnalyzer):
        self.analyzer = analyzer

    def generate(self):
        try:
            result = self.analyzer.analyze()
            time.sleep(1)
            log_result(f"Analysis completed successfully ({result} words)")
        except Exception as e:
            log_result(f"Analysis failed: {e}")


def main():
    analyzer = FileAnalyzer("sample.txt")
    report = ReportGenerator(analyzer)
    report.generate()


if __name__ == "__main__":
    main()

