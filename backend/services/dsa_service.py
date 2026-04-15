"""
DSA Service:
- Question bank (seed data)
- Journey mode logic
- Code evaluation via LLM
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import ast
import json
import subprocess
import tempfile
from backend.services.llm_service import llm_call, llm_json

DSA_QUESTION_BANK = [
    # ─── MATH ────────────────────────────────────────────────────────────────
    {
        "category": "Math", "difficulty": "easy", "title": "Sum of Digits",
        "description": "Given a non-negative integer n, return the sum of its digits.\n\nExample: n=123 → 6 (1+2+3)",
        "examples": [{"input": "n = 123", "output": "6"}, {"input": "n = 0", "output": "0"}],
        "constraints": "0 <= n <= 10^9",
        "starter_code": "def sum_of_digits(n: int) -> int:\n    # your code here\n    pass",
        "test_cases": [
            {"input": "123", "expected_output": "6"},
            {"input": "0", "expected_output": "0"},
            {"input": "999", "expected_output": "27"},
        ],
        "tags": ["math", "easy"],
    },
    {
        "category": "Math", "difficulty": "easy", "title": "Palindrome Number",
        "description": "Determine whether an integer is a palindrome without converting to string.",
        "examples": [{"input": "x = 121", "output": "True"}, {"input": "x = -121", "output": "False"}],
        "constraints": "-2^31 <= x <= 2^31 - 1",
        "starter_code": "def is_palindrome(x: int) -> bool:\n    pass",
        "test_cases": [
            {"input": "121", "expected_output": "True"},
            {"input": "-121", "expected_output": "False"},
            {"input": "10", "expected_output": "False"},
        ],
        "tags": ["math", "easy"],
    },
    {
        "category": "Math", "difficulty": "medium", "title": "Count Primes",
        "description": "Count the number of prime numbers less than n using Sieve of Eratosthenes.",
        "examples": [{"input": "n = 10", "output": "4"}],
        "constraints": "0 <= n <= 5 * 10^6",
        "starter_code": "def count_primes(n: int) -> int:\n    pass",
        "test_cases": [
            {"input": "10", "expected_output": "4"},
            {"input": "0", "expected_output": "0"},
            {"input": "1", "expected_output": "0"},
        ],
        "tags": ["math", "sieve", "medium"],
    },
    {
        "category": "Math", "difficulty": "hard", "title": "Integer to Roman",
        "description": "Convert an integer to Roman numeral. Valid range: 1 to 3999.",
        "examples": [{"input": "num = 3", "output": "III"}, {"input": "num = 58", "output": "LVIII"}],
        "constraints": "1 <= num <= 3999",
        "starter_code": "def int_to_roman(num: int) -> str:\n    pass",
        "test_cases": [
            {"input": "3", "expected_output": "III"},
            {"input": "58", "expected_output": "LVIII"},
            {"input": "1994", "expected_output": "MCMXCIV"},
        ],
        "tags": ["math", "string", "hard"],
    },
    # ─── ARRAYS ──────────────────────────────────────────────────────────────
    {
        "category": "Arrays", "difficulty": "easy", "title": "Two Sum",
        "description": "Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.",
        "examples": [{"input": "nums=[2,7,11,15], target=9", "output": "[0,1]"}],
        "constraints": "2 <= nums.length <= 10^4; -10^9 <= nums[i] <= 10^9",
        "starter_code": "def two_sum(nums: list, target: int) -> list:\n    pass",
        "test_cases": [
            {"input": "[2,7,11,15], 9", "expected_output": "[0, 1]"},
            {"input": "[3,2,4], 6", "expected_output": "[1, 2]"},
        ],
        "tags": ["array", "hash-map", "easy"],
    },
    {
        "category": "Arrays", "difficulty": "easy", "title": "Best Time to Buy and Sell Stock",
        "description": "Given prices array, find max profit from one buy-sell transaction.",
        "examples": [{"input": "prices=[7,1,5,3,6,4]", "output": "5"}],
        "constraints": "1 <= prices.length <= 10^5",
        "starter_code": "def max_profit(prices: list) -> int:\n    pass",
        "test_cases": [
            {"input": "[7,1,5,3,6,4]", "expected_output": "5"},
            {"input": "[7,6,4,3,1]", "expected_output": "0"},
        ],
        "tags": ["array", "greedy", "easy"],
    },
    {
        "category": "Arrays", "difficulty": "medium", "title": "Product of Array Except Self",
        "description": "Given array nums, return array output where output[i] = product of all nums except nums[i]. O(n) time, no division.",
        "examples": [{"input": "nums=[1,2,3,4]", "output": "[24,12,8,6]"}],
        "constraints": "2 <= nums.length <= 10^5",
        "starter_code": "def product_except_self(nums: list) -> list:\n    pass",
        "test_cases": [
            {"input": "[1,2,3,4]", "expected_output": "[24, 12, 8, 6]"},
            {"input": "[-1,1,0,-3,3]", "expected_output": "[0, 0, 9, 0, 0]"},
        ],
        "tags": ["array", "prefix-sum", "medium"],
    },
    {
        "category": "Arrays", "difficulty": "hard", "title": "Trapping Rain Water",
        "description": "Given n non-negative integers representing elevation map, compute how much water it can trap.",
        "examples": [{"input": "height=[0,1,0,2,1,0,1,3,2,1,2,1]", "output": "6"}],
        "constraints": "n == height.length; 0 <= height[i] <= 10^5",
        "starter_code": "def trap(height: list) -> int:\n    pass",
        "test_cases": [
            {"input": "[0,1,0,2,1,0,1,3,2,1,2,1]", "expected_output": "6"},
            {"input": "[4,2,0,3,2,5]", "expected_output": "9"},
        ],
        "tags": ["array", "two-pointers", "hard"],
    },
    # ─── STRINGS ─────────────────────────────────────────────────────────────
    {
        "category": "Strings", "difficulty": "easy", "title": "Valid Anagram",
        "description": "Given two strings s and t, return true if t is an anagram of s.",
        "examples": [{"input": 's="anagram", t="nagaram"', "output": "True"}],
        "constraints": "1 <= s.length, t.length <= 5*10^4",
        "starter_code": "def is_anagram(s: str, t: str) -> bool:\n    pass",
        "test_cases": [
            {"input": '"anagram", "nagaram"', "expected_output": "True"},
            {"input": '"rat", "car"', "expected_output": "False"},
        ],
        "tags": ["string", "hash-map", "easy"],
    },
    {
        "category": "Strings", "difficulty": "medium", "title": "Longest Substring Without Repeating Characters",
        "description": "Find the length of the longest substring without repeating characters.",
        "examples": [{"input": 's="abcabcbb"', "output": "3"}],
        "constraints": "0 <= s.length <= 5*10^4",
        "starter_code": "def length_of_longest_substring(s: str) -> int:\n    pass",
        "test_cases": [
            {"input": '"abcabcbb"', "expected_output": "3"},
            {"input": '"bbbbb"', "expected_output": "1"},
            {"input": '"pwwkew"', "expected_output": "3"},
        ],
        "tags": ["string", "sliding-window", "medium"],
    },
    {
        "category": "Strings", "difficulty": "hard", "title": "Minimum Window Substring",
        "description": "Given strings s and t, return the minimum window in s that contains all characters of t.",
        "examples": [{"input": 's="ADOBECODEBANC", t="ABC"', "output": '"BANC"'}],
        "constraints": "1 <= m, n <= 10^5",
        "starter_code": "def min_window(s: str, t: str) -> str:\n    pass",
        "test_cases": [
            {"input": '"ADOBECODEBANC", "ABC"', "expected_output": "BANC"},
            {"input": '"a", "a"', "expected_output": "a"},
        ],
        "tags": ["string", "sliding-window", "hard"],
    },
    # ─── LINKED LISTS ─────────────────────────────────────────────────────────
    {
        "category": "Linked Lists", "difficulty": "easy", "title": "Reverse Linked List",
        "description": "Reverse a singly linked list. Return the new head.\n\nNote: Implement using the ListNode class provided.",
        "examples": [{"input": "1->2->3->4->5", "output": "5->4->3->2->1"}],
        "constraints": "0 <= n <= 5000",
        "starter_code": "class ListNode:\n    def __init__(self, val=0, next=None):\n        self.val = val\n        self.next = next\n\ndef reverse_list(head):\n    pass",
        "test_cases": [
            {"input": "[1,2,3,4,5]", "expected_output": "[5,4,3,2,1]"},
            {"input": "[]", "expected_output": "[]"},
        ],
        "tags": ["linked-list", "easy"],
    },
    {
        "category": "Linked Lists", "difficulty": "medium", "title": "Detect Cycle in Linked List",
        "description": "Given head of linked list, return the node where cycle begins, or null if no cycle. Use Floyd's algorithm.",
        "examples": [{"input": "3->2->0->-4 (tail connects to node 1)", "output": "node with value 2"}],
        "constraints": "0 <= n <= 10^4",
        "starter_code": "class ListNode:\n    def __init__(self, x):\n        self.val = x\n        self.next = None\n\ndef detect_cycle(head):\n    pass",
        "test_cases": [],
        "tags": ["linked-list", "two-pointers", "medium"],
    },
    # ─── TREES ───────────────────────────────────────────────────────────────
    {
        "category": "Trees", "difficulty": "easy", "title": "Maximum Depth of Binary Tree",
        "description": "Given the root of a binary tree, return its maximum depth.",
        "examples": [{"input": "[3,9,20,null,null,15,7]", "output": "3"}],
        "constraints": "0 <= n <= 10^4",
        "starter_code": "class TreeNode:\n    def __init__(self, val=0, left=None, right=None):\n        self.val = val\n        self.left = left\n        self.right = right\n\ndef max_depth(root) -> int:\n    pass",
        "test_cases": [{"input": "[3,9,20,null,null,15,7]", "expected_output": "3"}],
        "tags": ["tree", "dfs", "easy"],
    },
    {
        "category": "Trees", "difficulty": "medium", "title": "Binary Tree Level Order Traversal",
        "description": "Return the level order traversal of node values as a list of lists.",
        "examples": [{"input": "[3,9,20,null,null,15,7]", "output": "[[3],[9,20],[15,7]]"}],
        "constraints": "0 <= n <= 2000",
        "starter_code": "from collections import deque\n\ndef level_order(root) -> list:\n    pass",
        "test_cases": [],
        "tags": ["tree", "bfs", "medium"],
    },
    # ─── GRAPHS ──────────────────────────────────────────────────────────────
    {
        "category": "Graphs", "difficulty": "medium", "title": "Number of Islands",
        "description": "Count number of islands in a 2D grid of '1's (land) and '0's (water).",
        "examples": [{"input": 'grid=[["1","1","0"],["0","1","0"],["0","0","1"]]', "output": "2"}],
        "constraints": "1 <= m, n <= 300",
        "starter_code": "def num_islands(grid: list) -> int:\n    pass",
        "test_cases": [{"input": '[["1","1","0","0"],["1","1","0","0"],["0","0","1","0"],["0","0","0","1"]]', "expected_output": "3"}],
        "tags": ["graph", "dfs", "bfs", "medium"],
    },
    {
        "category": "Graphs", "difficulty": "hard", "title": "Course Schedule II",
        "description": "Given numCourses and prerequisites, return the ordering to finish all courses. Return empty array if impossible.",
        "examples": [{"input": "numCourses=4, prerequisites=[[1,0],[2,0],[3,1],[3,2]]", "output": "[0,1,2,3]"}],
        "constraints": "1 <= numCourses <= 2000",
        "starter_code": "def find_order(numCourses: int, prerequisites: list) -> list:\n    pass",
        "test_cases": [],
        "tags": ["graph", "topological-sort", "hard"],
    },
    # ─── DYNAMIC PROGRAMMING ─────────────────────────────────────────────────
    {
        "category": "Dynamic Programming", "difficulty": "easy", "title": "Climbing Stairs",
        "description": "Count distinct ways to climb n steps, taking 1 or 2 steps at a time.",
        "examples": [{"input": "n=3", "output": "3"}],
        "constraints": "1 <= n <= 45",
        "starter_code": "def climb_stairs(n: int) -> int:\n    pass",
        "test_cases": [{"input": "2", "expected_output": "2"}, {"input": "3", "expected_output": "3"}],
        "tags": ["dp", "fibonacci", "easy"],
    },
    {
        "category": "Dynamic Programming", "difficulty": "medium", "title": "Coin Change",
        "description": "Return fewest coins needed to make up amount. Return -1 if not possible.",
        "examples": [{"input": "coins=[1,5,11], amount=15", "output": "3"}],
        "constraints": "1 <= coins.length <= 12; 0 <= amount <= 10^4",
        "starter_code": "def coin_change(coins: list, amount: int) -> int:\n    pass",
        "test_cases": [{"input": "[1,5,11], 15", "expected_output": "3"}, {"input": "[2], 3", "expected_output": "-1"}],
        "tags": ["dp", "bfs", "medium"],
    },
    {
        "category": "Dynamic Programming", "difficulty": "hard", "title": "Longest Increasing Subsequence",
        "description": "Return the length of the longest strictly increasing subsequence in O(n log n).",
        "examples": [{"input": "nums=[10,9,2,5,3,7,101,18]", "output": "4"}],
        "constraints": "1 <= nums.length <= 2500",
        "starter_code": "def length_of_lis(nums: list) -> int:\n    pass",
        "test_cases": [{"input": "[10,9,2,5,3,7,101,18]", "expected_output": "4"}, {"input": "[0,1,0,3,2,3]", "expected_output": "4"}],
        "tags": ["dp", "binary-search", "hard"],
    },
]

DSA_CATEGORIES_ORDER = [
    "Math", "Arrays", "Strings", "Linked Lists", "Trees", "Graphs", "Dynamic Programming"
]


def seed_questions(db):
    """Seed question bank into MySQL if empty."""
    from database.models import DSAQuestion
    existing = db.query(DSAQuestion).count()
    if existing > 0:
        return existing

    for q in DSA_QUESTION_BANK:
        question = DSAQuestion(
            category=q["category"],
            difficulty=q["difficulty"],
            title=q["title"],
            description=q["description"],
            examples=q["examples"],
            constraints=q["constraints"],
            starter_code=q["starter_code"],
            test_cases=q["test_cases"],
            tags=q["tags"],
        )
        db.add(question)
    db.commit()
    return len(DSA_QUESTION_BANK)


CODE_REVIEW_PROMPT = """
You are an expert software engineer. Review the following Python solution.

QUESTION: {title}
DESCRIPTION: {description}

USER'S CODE:
```python
{code}
```

Test Results: {test_results}

Return ONLY a valid JSON:
{{
  "is_correct": <true|false>,
  "time_complexity": "O(...)",
  "space_complexity": "O(...)",
  "code_quality_score": <0-100>,
  "review": "detailed review of the solution approach",
  "optimizations": ["suggestion 1", "suggestion 2"],
  "bugs_found": ["bug 1 if any"],
  "overall_feedback": "2-3 sentence summary"
}}
"""


def _find_function_name(code: str, fallback_name: str | None = None) -> str | None:
    if fallback_name:
        return fallback_name
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            return node.name
    return None


def _parse_test_input(inp: str):
    if inp is None:
        return None
    raw = str(inp).strip()
    if raw == "":
        return ()
    try:
        return ast.literal_eval(raw)
    except Exception:
        return raw


def _normalize_output(output: str) -> str:
    return output.strip().replace("\\r\\n", "\\n").replace("'", '"')


def run_test_cases(code: str, test_cases: list, function_name: str = None) -> dict:
    """Execute user code against test cases safely using subprocess."""
    results = []
    passed = 0
    target_function = _find_function_name(code, function_name)

    if not target_function:
        return {
            "total": len(test_cases),
            "passed": 0,
            "results": [{
                "input": tc.get("input", ""),
                "expected": str(tc.get("expected_output", "")),
                "got": "No valid function definition found",
                "passed": False,
            } for tc in test_cases],
            "all_passed": False,
        }

    for tc in test_cases:
        inp = tc.get("input", "")
        expected = str(tc.get("expected_output", ""))
        parsed_input = _parse_test_input(inp)

        runner = f"""
import ast
import json
import sys

{code}

def _call_target():
    fn = globals().get({repr(target_function)})
    if fn is None:
        raise NameError('Target function not found: {target_function}')

    args = {repr(parsed_input)}
    if isinstance(args, tuple):
        return fn(*args)
    return fn(args)

try:
    result = _call_target()
    print("__RESULT__" + json.dumps(result, default=str))
except Exception as e:
    print('ERROR:' + str(e))
"""

        try:
            with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False, encoding="utf-8") as f:
                f.write(runner)
                fname = f.name
            result = subprocess.run(
                [sys.executable, fname],
                capture_output=True, text=True, timeout=10
            )
            output = result.stdout.strip() or result.stderr.strip()
            os.unlink(fname)

            if output.startswith("ERROR:"):
                got = output
                ok = False
            else:
                # Ignore any auxiliary output and focus on the marked result line
                got_line = None
                for line in output.splitlines()[::-1]:
                    if line.startswith("__RESULT__"):
                        got_line = line[len("__RESULT__"):]
                        break
                got = got_line if got_line is not None else output
                ok = _normalize_output(got) == _normalize_output(expected)

            if ok:
                passed += 1
            results.append({"input": inp, "expected": expected, "got": got, "passed": ok})
        except Exception as e:
            results.append({"input": inp, "expected": expected, "got": str(e), "passed": False})

    return {
        "total": len(test_cases),
        "passed": passed,
        "results": results,
        "all_passed": passed == len(test_cases),
    }


def review_code(code: str, question: dict, test_results: dict) -> dict:
    prompt = CODE_REVIEW_PROMPT.format(
        title=question.get("title", ""),
        description=question.get("description", "")[:1000],
        code=code[:2000],
        test_results=json.dumps(test_results),
    )
    return llm_json(prompt)


def get_next_journey_question(db, user_id: int) -> dict | None:
    """
    Get the next question for the DSA Journey mode.
    Logic:
    - Track per user: current_category, current_difficulty
    - If user solved easy → give medium; if medium → give hard; if hard → next category
    - If user fails easy → give another easy from same category
    """
    from database.models import DSAProgress, DSAQuestion, JourneyState
    from sqlalchemy import and_

    state = db.query(JourneyState).filter(JourneyState.user_id == user_id).first()
    if not state:
        state = JourneyState(user_id=user_id, current_category="Math", current_difficulty="easy")
        db.add(state)
        db.commit()
        db.refresh(state)

    solved_ids = [p.question_id for p in db.query(DSAProgress).filter(
        and_(DSAProgress.user_id == user_id, DSAProgress.is_correct == True)
    ).all()]

    question = db.query(DSAQuestion).filter(
        and_(
            DSAQuestion.category == state.current_category,
            DSAQuestion.difficulty == state.current_difficulty,
            ~DSAQuestion.id.in_(solved_ids) if solved_ids else True,
        )
    ).first()

    return question
