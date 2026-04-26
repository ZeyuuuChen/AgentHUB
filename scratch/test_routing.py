import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

from router import TaskPlanner

def test_planner():
    test_cases = [
        "Generate a poster for Oktoberfest",
        "Generate a short podcast introducing Oktoberfest",
        "写一篇关于慕尼黑啤酒节的文章",
        "制作一个关于慕尼黑啤酒节的短视频",
        "生一张慕尼黑啤酒节的海报",
        "生成一短简短的介绍慕尼黑啤酒节的播客"
    ]
    
    print("=== TaskPlanner Verification ===")
    for task in test_cases:
        plan = TaskPlanner.plan(task)
        print(f"Task: {task}")
        print(f"Plan: {plan}")
        print("-" * 20)

if __name__ == "__main__":
    test_planner()
