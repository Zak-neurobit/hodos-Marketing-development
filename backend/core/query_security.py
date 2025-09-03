"""Query security utilities for OWASP A03 injection prevention.

Provides parameterized query helpers and SQL injection prevention.
"""

import re
from typing import Any, Dict, Union
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class QuerySecurityError(Exception):
    """Exception raised for query security violations."""
    pass


class QuerySanitizer:
    """Query sanitization and validation utilities."""
    
    # Patterns that might indicate SQL injection attempts
    DANGEROUS_PATTERNS = [
        r"(\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b)",
        r"(--|/\*|\*/|;)",
        r"(\b(or|and)\s+\d+\s*=\s*\d+)",
        r"(\'\s*(or|and)\s+\'\d+\'\s*=\s*\'\d+\')",
        r"(\bunion\s+select)",
        r"(\bselect\s+.*\bfrom\s+)",
    ]
    
    # Compiled regex patterns for efficiency
    _compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in DANGEROUS_PATTERNS]
    
    @classmethod
    def validate_input(cls, value: str, field_name: str = "input") -> str:
        """Validate input for potential SQL injection patterns.
        
        Args:
            value: Input value to validate
            field_name: Name of the field for error messages
            
        Returns:
            The validated input value
            
        Raises:
            QuerySecurityError: If dangerous patterns are detected
        """
        if not isinstance(value, str):
            return value
            
        # Check for dangerous patterns
        for pattern in cls._compiled_patterns:
            if pattern.search(value):
                raise QuerySecurityError(
                    f"Potentially dangerous SQL pattern detected in {field_name}: {value[:100]}"
                )
        
        return value
    
    @classmethod
    def sanitize_table_name(cls, table_name: str) -> str:
        """Sanitize table name to prevent injection.
        
        Args:
            table_name: Table name to sanitize
            
        Returns:
            Sanitized table name
            
        Raises:
            QuerySecurityError: If table name contains invalid characters
        """
        # Only allow alphanumeric characters, underscores, and dots
        if not re.match(r'^[a-zA-Z0-9_\.]+$', table_name):
            raise QuerySecurityError(f"Invalid table name: {table_name}")
        
        return table_name
    
    @classmethod
    def sanitize_column_name(cls, column_name: str) -> str:
        """Sanitize column name to prevent injection.
        
        Args:
            column_name: Column name to sanitize
            
        Returns:
            Sanitized column name
            
        Raises:
            QuerySecurityError: If column name contains invalid characters
        """
        # Only allow alphanumeric characters and underscores
        if not re.match(r'^[a-zA-Z0-9_]+$', column_name):
            raise QuerySecurityError(f"Invalid column name: {column_name}")
        
        return column_name


class SecureQueryBuilder:
    """Builder for creating secure parameterized queries."""
    
    def __init__(self, session: AsyncSession):
        """Initialize with database session.
        
        Args:
            session: SQLAlchemy async session
        """
        self.session = session
        self.sanitizer = QuerySanitizer()
    
    async def select_by_id(self, table_name: str, id_value: Union[str, int], columns: list[str] = None) -> Any:
        """Secure select by ID query.
        
        Args:
            table_name: Name of the table
            id_value: ID value to search for
            columns: List of columns to select (default: all)
            
        Returns:
            Query result
        """
        # Sanitize inputs
        table_name = self.sanitizer.sanitize_table_name(table_name)
        columns_str = "*"
        
        if columns:
            sanitized_columns = [self.sanitizer.sanitize_column_name(col) for col in columns]
            columns_str = ", ".join(sanitized_columns)
        
        # Use parameterized query
        query = text(f"SELECT {columns_str} FROM {table_name} WHERE id = :id_value")
        result = await self.session.execute(query, {"id_value": id_value})
        return result.fetchone()
    
    async def select_by_field(
        self, 
        table_name: str, 
        field_name: str, 
        field_value: Any, 
        columns: list[str] = None
    ) -> Any:
        """Secure select by field query.
        
        Args:
            table_name: Name of the table
            field_name: Name of the field to filter by
            field_value: Value to filter by
            columns: List of columns to select (default: all)
            
        Returns:
            Query result
        """
        # Sanitize inputs
        table_name = self.sanitizer.sanitize_table_name(table_name)
        field_name = self.sanitizer.sanitize_column_name(field_name)
        columns_str = "*"
        
        if columns:
            sanitized_columns = [self.sanitizer.sanitize_column_name(col) for col in columns]
            columns_str = ", ".join(sanitized_columns)
        
        # Validate field value if it's a string
        if isinstance(field_value, str):
            field_value = self.sanitizer.validate_input(field_value, field_name)
        
        # Use parameterized query
        query = text(f"SELECT {columns_str} FROM {table_name} WHERE {field_name} = :field_value")
        result = await self.session.execute(query, {"field_value": field_value})
        return result.fetchall()
    
    async def update_by_id(
        self, 
        table_name: str, 
        id_value: Union[str, int], 
        updates: Dict[str, Any]
    ) -> bool:
        """Secure update by ID query.
        
        Args:
            table_name: Name of the table
            id_value: ID of the record to update
            updates: Dictionary of field->value updates
            
        Returns:
            True if update was successful
        """
        # Sanitize inputs
        table_name = self.sanitizer.sanitize_table_name(table_name)
        
        if not updates:
            return False
        
        # Build SET clause with parameterized values
        set_clauses = []
        params = {"id_value": id_value}
        
        for field, value in updates.items():
            sanitized_field = self.sanitizer.sanitize_column_name(field)
            param_name = f"update_{field}"
            
            # Validate string values
            if isinstance(value, str):
                value = self.sanitizer.validate_input(value, field)
            
            set_clauses.append(f"{sanitized_field} = :{param_name}")
            params[param_name] = value
        
        set_clause = ", ".join(set_clauses)
        query = text(f"UPDATE {table_name} SET {set_clause} WHERE id = :id_value")
        
        result = await self.session.execute(query, params)
        await self.session.commit()
        
        return result.rowcount > 0
    
    async def delete_by_id(self, table_name: str, id_value: Union[str, int]) -> bool:
        """Secure delete by ID query.
        
        Args:
            table_name: Name of the table
            id_value: ID of the record to delete
            
        Returns:
            True if deletion was successful
        """
        # Sanitize inputs
        table_name = self.sanitizer.sanitize_table_name(table_name)
        
        # Use parameterized query
        query = text(f"DELETE FROM {table_name} WHERE id = :id_value")
        result = await self.session.execute(query, {"id_value": id_value})
        await self.session.commit()
        
        return result.rowcount > 0


class SearchQueryBuilder:
    """Builder for secure search queries with LIKE operations."""
    
    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session
        self.sanitizer = QuerySanitizer()
    
    def _escape_like_pattern(self, pattern: str) -> str:
        """Escape special characters in LIKE patterns.
        
        Args:
            pattern: Search pattern
            
        Returns:
            Escaped pattern safe for LIKE queries
        """
        # Escape special LIKE characters
        pattern = pattern.replace("\\", "\\\\")
        pattern = pattern.replace("%", "\\%")
        pattern = pattern.replace("_", "\\_")
        pattern = pattern.replace("[", "\\[")
        return pattern
    
    async def search_by_field(
        self,
        table_name: str,
        field_name: str,
        search_term: str,
        columns: list[str] = None,
        exact_match: bool = False
    ) -> list:
        """Secure search by field with LIKE operation.
        
        Args:
            table_name: Name of the table
            field_name: Name of the field to search in
            search_term: Term to search for
            columns: List of columns to select (default: all)
            exact_match: If True, performs exact match instead of LIKE
            
        Returns:
            List of matching records
        """
        # Sanitize inputs
        table_name = self.sanitizer.sanitize_table_name(table_name)
        field_name = self.sanitizer.sanitize_column_name(field_name)
        search_term = self.sanitizer.validate_input(search_term, "search_term")
        
        columns_str = "*"
        if columns:
            sanitized_columns = [self.sanitizer.sanitize_column_name(col) for col in columns]
            columns_str = ", ".join(sanitized_columns)
        
        if exact_match:
            query = text(f"SELECT {columns_str} FROM {table_name} WHERE {field_name} = :search_term")
            params = {"search_term": search_term}
        else:
            # Escape and wrap with wildcards for LIKE search
            escaped_term = self._escape_like_pattern(search_term)
            like_pattern = f"%{escaped_term}%"
            query = text(f"SELECT {columns_str} FROM {table_name} WHERE {field_name} LIKE :search_pattern ESCAPE '\\'")
            params = {"search_pattern": like_pattern}
        
        result = await self.session.execute(query, params)
        return result.fetchall()


# Utility functions for common secure operations
async def secure_count_records(session: AsyncSession, table_name: str, conditions: Dict[str, Any] = None) -> int:
    """Securely count records in a table.
    
    Args:
        session: Database session
        table_name: Name of the table
        conditions: Optional WHERE conditions as field->value dict
        
    Returns:
        Number of records
    """
    sanitizer = QuerySanitizer()
    table_name = sanitizer.sanitize_table_name(table_name)
    
    if conditions:
        where_clauses = []
        params = {}
        
        for field, value in conditions.items():
            sanitized_field = sanitizer.sanitize_column_name(field)
            param_name = f"cond_{field}"
            
            if isinstance(value, str):
                value = sanitizer.validate_input(value, field)
            
            where_clauses.append(f"{sanitized_field} = :{param_name}")
            params[param_name] = value
        
        where_clause = " AND ".join(where_clauses)
        query = text(f"SELECT COUNT(*) FROM {table_name} WHERE {where_clause}")
        result = await session.execute(query, params)
    else:
        query = text(f"SELECT COUNT(*) FROM {table_name}")
        result = await session.execute(query)
    
    return result.scalar()


async def secure_record_exists(
    session: AsyncSession, 
    table_name: str, 
    field_name: str, 
    field_value: Any
) -> bool:
    """Securely check if a record exists.
    
    Args:
        session: Database session
        table_name: Name of the table
        field_name: Name of the field to check
        field_value: Value to check for
        
    Returns:
        True if record exists, False otherwise
    """
    sanitizer = QuerySanitizer()
    table_name = sanitizer.sanitize_table_name(table_name)
    field_name = sanitizer.sanitize_column_name(field_name)
    
    if isinstance(field_value, str):
        field_value = sanitizer.validate_input(field_value, field_name)
    
    query = text(f"SELECT 1 FROM {table_name} WHERE {field_name} = :field_value LIMIT 1")
    result = await session.execute(query, {"field_value": field_value})
    
    return result.fetchone() is not None


# Migration utility to scan for unsafe queries
def scan_file_for_unsafe_queries(file_path: str) -> list[dict]:
    """Scan a Python file for potentially unsafe database queries.
    
    Args:
        file_path: Path to the Python file to scan
        
    Returns:
        List of potential issues found
    """
    issues = []
    
    # Patterns that might indicate unsafe queries
    unsafe_patterns = [
        (r'execute\s*\(\s*f["\']', "f-string in execute() - potential SQL injection"),
        (r'execute\s*\(\s*["\'].*\{.*\}.*["\']', "String formatting in execute() - potential SQL injection"),
        (r'execute\s*\(\s*.*\+.*\)', "String concatenation in execute() - potential SQL injection"),
        (r'execute\s*\(\s*.*%.*\)', "String interpolation in execute() - potential SQL injection"),
    ]
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.splitlines()
            
            for line_num, line in enumerate(lines, 1):
                for pattern, message in unsafe_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        issues.append({
                            "file": file_path,
                            "line": line_num,
                            "content": line.strip(),
                            "issue": message,
                            "severity": "HIGH"
                        })
    except (IOError, UnicodeDecodeError) as e:
        issues.append({
            "file": file_path,
            "line": 0,
            "content": "",
            "issue": f"Error reading file: {str(e)}",
            "severity": "ERROR"
        })
    
    return issues