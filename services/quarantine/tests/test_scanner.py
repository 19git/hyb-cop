import pytest
from service import scan_for_threats

def test_clean_text():
    result = scan_for_threats("This is normal text")
    assert result["has_threats"] == False
    assert result["text_length"] == 19

def test_sql_injection():
    result = scan_for_threats("' OR '1'='1")
    assert result["has_threats"] == True
    assert any(t["type"] == "sql_injection" for t in result["threats"])

def test_xss():
    result = scan_for_threats("<script>alert('xss')</script>")
    assert result["has_threats"] == True
    assert any(t["type"] == "xss" for t in result["threats"])

def test_pii_email():
    result = scan_for_threats("Contact me at test@example.com")
    assert result["has_threats"] == True
    assert any(t["type"] == "pii" and t["subtype"] == "email" for t in result["threats"])
