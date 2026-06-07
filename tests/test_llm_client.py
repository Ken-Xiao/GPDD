def test_mock_client_analyze():
    from gpdd_os.llm_client import get_llm_client, reset_client
    reset_client()
    client = get_llm_client("mock")
    result = client.analyze_text("分析基金业绩", context={"fund_count": 5})
    assert result.success
    assert result.content
    assert result.model == "mock-v1"
    assert result.usage["tokens_in"] > 0

def test_mock_client_classify():
    from gpdd_os.llm_client import get_llm_client, reset_client
    reset_client()
    client = get_llm_client("mock")
    result = client.classify("这是一份基金运营报告", ["财务报表", "基金运营", "法律文件"])
    assert result.content == "财务报表"

def test_mock_client_extract():
    from gpdd_os.llm_client import get_llm_client, reset_client
    reset_client()
    client = get_llm_client("mock")
    schema = {"properties": {"fund_name": {"type": "string"}, "dpi": {"type": "number"}}}
    result = client.extract_structured("基金A DPI为0.5", schema)
    import json
    data = json.loads(result.content)
    assert "fund_name" in data

def test_mock_client_summarize():
    from gpdd_os.llm_client import get_llm_client, reset_client
    reset_client()
    client = get_llm_client("mock")
    long_text = "这是一段很长的文字。" * 100
    result = client.summarize(long_text, max_length=50)
    assert result.success
    assert len(result.content) < len(long_text)

def test_call_log():
    from gpdd_os.llm_client import get_llm_client, reset_client, MockLLMClient
    reset_client()
    client = get_llm_client("mock")
    assert isinstance(client, MockLLMClient)
    client.analyze_text("test1")
    client.classify("test2", ["a", "b"])
    assert len(client.call_log) == 2
    assert client.call_log[0]["method"] == "analyze_text"

def test_register_client():
    from gpdd_os.llm_client import register_client, get_llm_client, reset_client, LLMClient, LLMResponse

    class CustomClient(LLMClient):
        def analyze_text(self, prompt, context=None): return LLMResponse(content="custom")
        def classify(self, text, categories): return LLMResponse(content="custom")
        def extract_structured(self, text, schema): return LLMResponse(content="{}")
        def summarize(self, text, max_length=200): return LLMResponse(content="custom")
        def compare_documents(self, doc_a, doc_b, focus=""): return LLMResponse(content="custom")

    register_client("custom", CustomClient)
    reset_client()
    client = get_llm_client("custom")
    assert client.analyze_text("test").content == "custom"
