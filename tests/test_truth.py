from remote_hunter.truth import validate_generated_text


def test_blocks_unsupported_authorization_claim():
    ok, issues = validate_generated_text('I am authorized to work in the United States.')
    assert not ok and issues

def test_allows_normal_application_text():
    ok, issues = validate_generated_text('I have built Python/FastAPI services for production systems.')
    assert ok and not issues
