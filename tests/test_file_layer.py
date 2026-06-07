from pathlib import Path

from gpdd_os.file_layer import classify_file, scan_data_room


def test_classify_known_gpdd_files():
    assert classify_file(Path("尽调项目初步资料需求清单-0201.xlsx")) == "PPC与资料需求清单"
    assert classify_file(Path("1.4 管理制度/01投资管理办法.pdf")) == "制度与治理文件"
    assert classify_file(Path("3.11基金合伙协议/北京国汽远思_合伙协议.pdf")) == "基金法律文件"
    assert classify_file(Path("4.1财务报表-财务报表/财报-管理人-202512.xlsx")) == "财务资料"
    assert classify_file(Path("3.4投资项目-项目分红退出/退出回单.png")) == "项目交易证据"
    assert classify_file(Path("3.4投资项目-项目分红退出/2.北京国汽产投-齐方退出股权转让协议.pdf")) == "项目交易证据"


def test_scan_data_room_returns_metadata(tmp_path):
    (tmp_path / "4.1财务报表-财务报表").mkdir()
    sample = tmp_path / "4.1财务报表-财务报表" / "财报-管理人-202512.xlsx"
    sample.write_bytes(b"not a real workbook")

    records = scan_data_room(tmp_path)

    assert len(records) == 1
    assert records[0].relative_path == "4.1财务报表-财务报表/财报-管理人-202512.xlsx"
    assert records[0].file_bucket == "财务资料"
    assert records[0].extension == ".xlsx"
    assert records[0].parse_status == "待解析"
