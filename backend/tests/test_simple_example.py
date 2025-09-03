"""Simple test example to verify pytest setup works."""

import pytest
from typing import List
import asyncio


def test_basic_math():
    """Test basic mathematical operations."""
    assert 2 + 2 == 4
    assert 10 - 5 == 5
    assert 3 * 4 == 12
    assert 15 / 3 == 5


def test_string_operations():
    """Test string operations."""
    text = "Hello, World!"
    assert len(text) == 13
    assert text.lower() == "hello, world!"
    assert text.startswith("Hello")
    assert text.endswith("!")


def test_list_operations():
    """Test list operations."""
    numbers: List[int] = [1, 2, 3, 4, 5]
    assert len(numbers) == 5
    assert numbers[0] == 1
    assert numbers[-1] == 5
    assert sum(numbers) == 15
    
    numbers.append(6)
    assert len(numbers) == 6


@pytest.mark.parametrize("input_num,expected", [
    (1, 2),
    (2, 4),
    (3, 6),
    (4, 8),
    (5, 10),
])
def test_double_number(input_num: int, expected: int):
    """Test parametrized double number function."""
    def double(n: int) -> int:
        return n * 2
    
    assert double(input_num) == expected


class TestCalculator:
    """Test class example."""
    
    def test_addition(self):
        """Test addition method."""
        assert self.add(2, 3) == 5
    
    def test_subtraction(self):
        """Test subtraction method."""
        assert self.subtract(10, 4) == 6
    
    def test_multiplication(self):
        """Test multiplication method."""
        assert self.multiply(3, 7) == 21
    
    def test_division(self):
        """Test division method."""
        assert self.divide(20, 4) == 5
    
    def test_division_by_zero(self):
        """Test division by zero raises exception."""
        with pytest.raises(ZeroDivisionError):
            self.divide(10, 0)
    
    @staticmethod
    def add(a: int, b: int) -> int:
        return a + b
    
    @staticmethod
    def subtract(a: int, b: int) -> int:
        return a - b
    
    @staticmethod
    def multiply(a: int, b: int) -> int:
        return a * b
    
    @staticmethod
    def divide(a: int, b: int) -> float:
        if b == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return a / b


@pytest.mark.asyncio
async def test_async_function():
    """Test async function example."""
    async def fetch_data(delay: float = 0.1) -> str:
        await asyncio.sleep(delay)
        return "data fetched"
    
    result = await fetch_data()
    assert result == "data fetched"


@pytest.fixture
def sample_data():
    """Fixture providing sample data."""
    return {
        "users": ["alice", "bob", "charlie"],
        "scores": [100, 85, 92],
        "active": True
    }


def test_with_fixture(sample_data):
    """Test using a fixture."""
    assert len(sample_data["users"]) == 3
    assert sample_data["users"][0] == "alice"
    assert max(sample_data["scores"]) == 100
    assert sample_data["active"] is True


@pytest.mark.slow
def test_slow_operation():
    """Test marked as slow."""
    import time
    time.sleep(0.1)  # Simulate slow operation
    assert True


@pytest.mark.unit
def test_unit_test():
    """Test marked as unit test."""
    assert "test" in "unittest"


@pytest.mark.integration
def test_integration_test():
    """Test marked as integration test."""
    # Simulate integration test
    components = ["api", "database", "cache"]
    assert all(component for component in components)


def test_exception_handling():
    """Test exception handling."""
    def risky_function(value: str) -> int:
        if not value.isdigit():
            raise ValueError("Value must be a digit")
        return int(value)
    
    # Test successful case
    assert risky_function("42") == 42
    
    # Test exception case
    with pytest.raises(ValueError, match="Value must be a digit"):
        risky_function("not_a_number")


def test_mocking_example():
    """Test with basic mocking."""
    from unittest.mock import Mock
    
    mock_service = Mock()
    mock_service.get_data.return_value = {"status": "success", "data": [1, 2, 3]}
    
    result = mock_service.get_data()
    assert result["status"] == "success"
    assert len(result["data"]) == 3
    mock_service.get_data.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])