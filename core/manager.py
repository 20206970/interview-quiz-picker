"""数据管理逻辑"""
import random


class QuestionManager:
    """管理题目、答案、来源等数据"""
    
    def __init__(self):
        self.questions = []
        self.answers = []
        self.file_sources = []
        self.loaded_files = {}
        self.current_index = -1
        self._shuffle_pool = []
        self._filter_file = None
        self._wrong_mode = False

    def add_questions(self, file_path, questions, answers):
        """添加题目"""
        n = len(questions)
        self.questions.extend(questions)
        self.answers.extend(answers)
        self.file_sources.extend([file_path] * n)
        self.loaded_files[file_path] = n

    def remove_file(self, file_path):
        """移除某个文件的所有题目"""
        if file_path not in self.loaded_files:
            return
        keep = [i for i, src in enumerate(self.file_sources) if src != file_path]
        self.questions = [self.questions[i] for i in keep]
        self.answers = [self.answers[i] for i in keep]
        self.file_sources = [self.file_sources[i] for i in keep]
        del self.loaded_files[file_path]
        self._shuffle_pool = []
        if self.current_index not in range(len(self.questions)):
            self.current_index = -1

    def clear_all(self):
        """清空所有题目"""
        self.questions.clear()
        self.answers.clear()
        self.file_sources.clear()
        self.loaded_files.clear()
        self.current_index = -1
        self._shuffle_pool = []

    def get_active_indices(self, wrong_set=None):
        """根据筛选+错题模式，返回当前可用题目的索引列表"""
        indices = list(range(len(self.questions)))
        if self._filter_file:
            indices = [i for i in indices if self.file_sources[i] == self._filter_file]
        if self._wrong_mode and wrong_set:
            indices = [i for i in indices if self.questions[i] in wrong_set]
        return indices

    def set_filter(self, file_path):
        """设置筛选文件"""
        self._filter_file = file_path
        self._shuffle_pool = []

    def toggle_wrong_mode(self):
        """切换错题模式"""
        self._wrong_mode = not self._wrong_mode
        self._shuffle_pool = []
        return self._wrong_mode

    def refill_pool(self, wrong_set=None):
        """重新填充洗牌池"""
        indices = self.get_active_indices(wrong_set)
        random.shuffle(indices)
        self._shuffle_pool = indices

    def pick_next_question(self, wrong_set=None):
        """从洗牌池中取下一题"""
        active = self.get_active_indices(wrong_set)
        if not active:
            return -1, False  # 返回 -1 和是否需要重新开始
        
        valid_pool = [i for i in self._shuffle_pool if i in active]
        if not valid_pool:
            self.refill_pool(wrong_set)
            valid_pool = list(self._shuffle_pool)
            need_refill = True
        else:
            need_refill = False
        
        self.current_index = valid_pool[0]
        self._shuffle_pool = [i for i in self._shuffle_pool if i != self.current_index]
        return self.current_index, need_refill

    def get_question_info(self, idx):
        """获取题目信息"""
        if idx < 0 or idx >= len(self.questions):
            return None, None, None
        return self.questions[idx], self.answers[idx], self.file_sources[idx]

    def get_stats(self):
        """获取统计信息"""
        return {
            "total_files": len(self.loaded_files),
            "total_questions": len(self.questions),
            "pool_remaining": len(self._shuffle_pool),
        }

