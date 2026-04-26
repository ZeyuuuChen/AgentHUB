import re
from router import TaskPlanner

def test():
    prompts = [
        "生成一段慕尼黑啤酒节的视频",
        "设计一张慕尼黑啤酒节海报",
        "给我讲个笑话",
        "画一个可爱的猫咪"
    ]
    
    for p in prompts:
        print(f"\n--- Testing prompt: {p} ---")
        plan = TaskPlanner.plan(p)
        print(f"Resulting Plan: {plan}")

if __name__ == "__main__":
    test()
