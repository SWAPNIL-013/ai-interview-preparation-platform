from backend.services.dsa_service import _find_function_name, _parse_test_input, run_test_cases


def test_find_function_name_returns_first_function():
    code = "def add(a, b):\n    return a + b\n\ndef other():\n    pass"
    assert _find_function_name(code) == "add"


def test_parse_test_input_literal_tuple():
    assert _parse_test_input("1, 2") == (1, 2)


def test_parse_test_input_list():
    assert _parse_test_input("[1, 2, 3]") == [1, 2, 3]


def test_run_test_cases_success():
    code = "def add(a, b):\n    return a + b"
    test_cases = [{"input": "1, 2", "expected_output": "3"}]
    result = run_test_cases(code, test_cases)
    assert result["all_passed"] is True
    assert result["passed"] == 1
    assert result["results"][0]["passed"] is True


def test_run_test_cases_no_function():
    code = "x = 5"
    test_cases = [{"input": "1", "expected_output": "1"}]
    result = run_test_cases(code, test_cases)
    assert result["passed"] == 0
    assert result["all_passed"] is False
    assert "No valid function definition found" in result["results"][0]["got"]
