"""
测试示例文件
"""


class UserManager:
    """用户管理类（存在职责过重问题）"""

    def __init__(self):
        self.users = []
        self.cache = {}

    def add_user(self, user):
        self.users.append(user)
        self.cache[user["id"]] = user

    def remove_user(self, user_id):
        for i, u in enumerate(self.users):
            if u["id"] == user_id:
                self.users.pop(i)
                self.cache.pop(user_id, None)
                return True
        return False

    def get_user(self, user_id):
        if user_id in self.cache:
            return self.cache[user_id]
        for u in self.users:
            if u["id"] == user_id:
                self.cache[user_id] = u
                return u
        return None

    def update_user(self, user_id, data):
        user = self.get_user(user_id)
        if user:
            user.update(data)
            self.cache[user_id] = user
            return True
        return False

    def validate_user(self, user):
        if not user.get("name"):
            return False, "Name is required"
        if not user.get("email"):
            return False, "Email is required"
        if "@" not in user.get("email", ""):
            return False, "Invalid email format"
        return True, ""

    def export_users(self, format="json"):
        if format == "json":
            import json
            return json.dumps(self.users)
        elif format == "csv":
            lines = ["id,name,email"]
            for u in self.users:
                lines.append(f"{u['id']},{u['name']},{u['email']}")
            return "\n".join(lines)
        return ""

    def import_users(self, data, format="json"):
        if format == "json":
            import json
            users = json.loads(data)
            for u in users:
                valid, _ = self.validate_user(u)
                if valid:
                    self.add_user(u)
        return len(self.users)


def calculate_stats(numbers):
    """计算统计信息（过长函数）"""
    if not numbers:
        return {}
    total = sum(numbers)
    count = len(numbers)
    average = total / count
    max_val = min_val = numbers[0]
    for n in numbers:
        if n > max_val:
            max_val = n
        if n < min_val:
            min_val = n
    sorted_numbers = sorted(numbers)
    median = (sorted_numbers[count // 2 - 1] + sorted_numbers[count // 2]) / 2 if count % 2 == 0 else sorted_numbers[count // 2]
    variance = sum((n - average) ** 2 for n in numbers) / count
    import math
    std_dev = math.sqrt(variance)
    return {"total": total, "count": count, "average": average, "max": max_val, "min": min_val, "median": median, "variance": variance, "std_dev": std_dev}


def process_data(data):
    """数据处理函数（深层嵌套）"""
    result = []
    for item in data:
        if item:
            if item.get("active"):
                if item.get("value"):
                    if item["value"] > 0:
                        processed = item["value"] * 2
                        if processed > 100:
                            processed = 100
                        result.append({"id": item["id"], "processed_value": processed, "status": "high"})
                    else:
                        result.append({"id": item["id"], "processed_value": 0, "status": "zero"})
                else:
                    result.append({"id": item["id"], "processed_value": 0, "status": "no_value"})
            else:
                result.append({"id": item["id"], "processed_value": 0, "status": "inactive"})
    return result
