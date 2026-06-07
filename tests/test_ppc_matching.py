from gpdd_os.file_layer import match_ppc_items
from gpdd_os.models import FileRecord


def test_match_ppc_items_marks_received_and_missing():
    files = [
        FileRecord("1.4 管理制度/01投资管理办法.pdf", "01投资管理办法.pdf", ".pdf", "制度与治理文件", 10),
        FileRecord("4.1财务报表-财务报表/财报-管理人-202512.xlsx", "财报-管理人-202512.xlsx", ".xlsx", "财务资料", 10),
    ]
    request_items = ["投资管理办法", "财务报表", "审计报告"]

    result = match_ppc_items(request_items, files)

    assert result["投资管理办法"]["状态"] == "已收到"
    assert result["财务报表"]["状态"] == "已收到"
    assert result["审计报告"]["状态"] == "缺失"
    assert result["审计报告"]["匹配文件"] == []
