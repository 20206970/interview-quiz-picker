"""文件存储操作"""
import json
import os


class StorageManager:
    """管理收藏和错题本的持久化存储"""
    
    def __init__(self, base_dir):
        self.base_dir = base_dir
        self.favorites_path = os.path.join(base_dir, "favorites.json")
        self.wrong_path = os.path.join(base_dir, "wrong.json")

    def load_favorites(self):
        """加载收藏"""
        if os.path.exists(self.favorites_path):
            try:
                data = json.load(open(self.favorites_path, encoding="utf-8"))
                return {k: list(v) for k, v in data.items()}
            except Exception:
                return {}
        return {}

    def save_favorites(self, favorites):
        """保存收藏"""
        try:
            with open(self.favorites_path, "w", encoding="utf-8") as f:
                json.dump(favorites, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def load_wrong(self):
        """加载错题本"""
        if os.path.exists(self.wrong_path):
            try:
                data = json.load(open(self.wrong_path, encoding="utf-8"))
                return set(data) if isinstance(data, list) else set()
            except Exception:
                return set()
        return set()

    def save_wrong(self, wrong_set):
        """保存错题本"""
        try:
            with open(self.wrong_path, "w", encoding="utf-8") as f:
                json.dump(list(wrong_set), f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

