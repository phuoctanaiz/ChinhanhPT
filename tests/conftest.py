import os

# Chạy Qt không cần màn hình khi test.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
