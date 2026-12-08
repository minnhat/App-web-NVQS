"""Các trường chứng từ theo Bảng 2.7 và Hình 1.1–1.14."""
# Khóa này đã được dùng trong chứng từ đã lưu.
BAN_THAN_FIELD = "III. Quá trình học tập, rèn luyện và công tác"
BAN_THAN_LABEL = "III. Tình hình kinh tế, chính trị, quá trình công tác của bản thân"
BAN_THAN_GUIDE = "Nêu thời gian, kết quả học tập, rèn luyện phấn đấu từ nhỏ đến thời điểm nhập ngũ."
BAN_THAN_DETAILS = "Nêu riêng tình hình kinh tế của bản thân (nghề nghiệp, việc làm, nguồn thu nhập) và quá trình tham gia tổ chức, sinh hoạt chính trị nếu có. Ghi rõ nội dung theo từng thời kỳ của bản khai."
POLITICAL_RESULT = "Kết luận tiêu chuẩn chính trị"
EXEMPT_REASON = "Lý do ghi trên quyết định"
SCREENING_RESULT = "Kết quả sơ tuyển"
EXAM_TIME = "Thời gian dự kiến khám"
EXAM_PLACE = "Địa điểm dự kiến khám"


def field_label(field):
    return {BAN_THAN_FIELD: BAN_THAN_LABEL, "Mẫu đơn": "Loại đơn",
            "Ý kiến xác nhận của cơ sở y tế": "Xác nhận tiền sử bệnh của y tế cơ sở"}.get(field, field)


TEN_MAU = {
    "MB01": "Căn cước công dân",
    "MB02": "Giấy triệu tập",
    "MB03": "Sơ yếu lý lịch nghĩa vụ quân sự",
    "MB04": "Giấy chứng nhận đăng ký nghĩa vụ quân sự",
    "MB05": "Đơn xin tạm hoãn gọi nhập ngũ",
    "MB06": "Đơn tình nguyện nhập ngũ",
    "MB07": "Phiếu sức khỏe nghĩa vụ quân sự",
    "MB08": "Báo cáo công dân đủ điều kiện nhập ngũ",
    "MB09": "Lệnh gọi nhập ngũ",
    "MB10": "Báo cáo công dân đang phục vụ tại ngũ",
}

FORMS = {
    "0101": ("Danh sách đăng ký theo kế hoạch",
        'Kế hoạch đăng ký|'
        'Nơi nhận danh sách'),
    "0102": ("Giấy triệu tập đăng ký NVQS",
        'Căn cứ|'
        'Thời gian có mặt|'
        'Địa điểm|'
        'Giấy tờ mang theo|'
        'Nơi nhận|'
        'Họ tên cha|'
        'Họ tên mẹ'),
    "0103": ("Đăng ký lần đầu và giấy chứng nhận",
        'Giấy căn cước xuất trình|'
        'Nơi đăng ký|'
        'Số giấy chứng nhận|'
        'Ngày cấp|'
        'Cơ quan cấp|'
        'Người ký chứng nhận|'
        'Ngày đăng ký|'
        'Họ chữ đệm và tên thường dùng|'
        'Họ tên khai sinh|'
        'Giới tính|'
        'Nơi đăng ký khai sinh|'
        'Quê quán|'
        'Dân tộc|'
        'Tôn giáo|'
        'Quốc tịch|'
        'Nơi thường trú của gia đình|'
        'Nơi ở hiện nay|'
        'Thành phần gia đình|'
        'Thành phần bản thân|'
        'Trình độ văn hóa|'
        'Năm tốt nghiệp|'
        'Ngành nghề đào tạo|'
        'Trình độ ngoại ngữ|'
        'Ngày vào Đảng|'
        'Ngày chính thức|'
        'Ngày vào Đoàn|'
        'Khen thưởng|'
        'Kỷ luật|'
        'Nghề nghiệp|'
        'Ngạch lương|'
        'Bậc lương|'
        'Nơi làm việc hoặc học tập|'
        'Cha: họ tên, năm sinh, nghề nghiệp, còn sống hoặc đã mất|'
        'Mẹ: họ tên, năm sinh, nghề nghiệp, còn sống hoặc đã mất|'
        'Vợ hoặc chồng: họ tên, năm sinh, nghề nghiệp|'
        'Số con|'
        'Số anh chị em, số trai gái, thứ tự trong gia đình|'
        'II. Tình hình kinh tế, chính trị của từng thân nhân qua các thời kỳ|'
        f'{BAN_THAN_FIELD}|'
        'Ngày khai và chữ ký công dân|'
        'IV. Nhận xét và đề nghị của chính quyền cấp xã|'
        'Trưởng công an hoặc cơ quan, tổ chức, doanh nghiệp ký|'
        'Chỉ huy trưởng quân sự ký|'
        'Chủ tịch UBND ký|'
        'V. Kết luận của cơ quan quân sự cấp huyện theo bản gốc|'
        'Ngày và chữ ký Chỉ huy trưởng|'
        'VI. Kết luận của Hội đồng NVQS cấp huyện trước khi công dân nhập ngũ theo bản gốc|'
        'Ngày và người ký thay mặt Hội đồng'),
    "0104": ("Biến động đã xác nhận",
        'Loại biến động|'
        'Nội dung thay đổi|'
        'Nơi đi hoặc đến'),
    "0105": ("Báo cáo rà soát",
        'Yêu cầu rà soát|'
        'Sai lệch và kết quả đối chiếu|'
        'Quyết định liên quan|'
        'Nơi nhận|'
        'Tình trạng sau rà soát'),
    "0201": ("Giấy triệu tập sơ tuyển",
        'Căn cứ|'
        'Thời gian có mặt|'
        'Địa điểm|'
        'Giấy tờ mang theo|'
        'Nơi nhận|'
        'Họ tên cha|'
        'Họ tên mẹ'),
    "0202": ("Phiếu tự khai và kết luận sơ tuyển",
        'Tỉnh, huyện theo phiếu|'
        'Giới tính|'
        'Nghề nghiệp|'
        'Dân tộc|'
        'Họ tên bố và năm sinh|'
        'Họ tên mẹ và năm sinh|'
        'Chỗ ở hiện nay của gia đình|'
        'Tiền sử gia đình|'
        'Tiền sử bản thân|'
        'Cam đoan của người khai|'
        'Xác nhận lý lịch của địa phương|'
        'Ý kiến xác nhận của cơ sở y tế|'
        'Người khai và ngày khai|'
        'Kết luận sơ tuyển|'
        'Tình trạng hồ sơ|'
        f'{SCREENING_RESULT}|{EXAM_TIME}|{EXAM_PLACE}'),
    "0203": ("Giấy triệu tập khám",
        'Căn cứ|'
        'Thời gian có mặt|'
        'Địa điểm|'
        'Giấy tờ mang theo|'
        'Nơi nhận|'
        'Họ tên cha|'
        'Họ tên mẹ'),
    "0204": ("Kết luận khám sức khỏe",
        'Công thức máu: HC, HST, TC, BC|'
        'Công thức bạch cầu: N, L, M, E, B|'
        'Nhóm máu ABO|'
        'Sinh hóa: AST, ALT, ure, creatinin, đường máu|'
        'Miễn dịch: HBsAg, anti-HCV, HIV|'
        'Nước tiểu: tỉ trọng, pH, BC, HC, nitrit, protein, glucose, cetonic, bilirubin, urobilinogen|'
        'Test ma túy tổng hợp|'
        'X-quang tim phổi|'
        'Siêu âm bụng tổng quát|'
        'Điện tim|'
        'Các xét nghiệm khác|'
        'Chiều cao, cân nặng, BMI và vòng ngực|'
        'Thị lực mắt phải và trái có kính, không kính|'
        'Thính lực tai phải và trái, nói thường và nói thầm|'
        'Mạch và huyết áp|'
        'Thể lực · Điểm|'
        'Thể lực · Lý do và kết quả|'
        'Thể lực · Bác sĩ, y sĩ khám|'
        'Mắt · Điểm|'
        'Mắt · Lý do và kết quả|'
        'Mắt · Bác sĩ, y sĩ khám|'
        'Tai mũi họng · Điểm|'
        'Tai mũi họng · Lý do và kết quả|'
        'Tai mũi họng · Bác sĩ, y sĩ khám|'
        'Răng hàm mặt · Điểm|'
        'Răng hàm mặt · Lý do và kết quả|'
        'Răng hàm mặt · Bác sĩ, y sĩ khám|'
        'Nội khoa · Điểm|'
        'Nội khoa · Lý do và kết quả|'
        'Nội khoa · Bác sĩ, y sĩ khám|'
        'Thần kinh · Điểm|'
        'Thần kinh · Lý do và kết quả|'
        'Thần kinh · Bác sĩ, y sĩ khám|'
        'Tâm thần · Điểm|'
        'Tâm thần · Lý do và kết quả|'
        'Tâm thần · Bác sĩ, y sĩ khám|'
        'Ngoại khoa · Điểm|'
        'Ngoại khoa · Lý do và kết quả|'
        'Ngoại khoa · Bác sĩ, y sĩ khám|'
        'Da liễu · Điểm|'
        'Da liễu · Lý do và kết quả|'
        'Da liễu · Bác sĩ, y sĩ khám|'
        'Sản phụ khoa · Điểm|'
        'Sản phụ khoa · Lý do và kết quả|'
        'Sản phụ khoa · Bác sĩ, y sĩ khám|'
        'Phân loại theo kết luận|'
        'Phân loại bằng chữ|'
        'Lý do và nhận xét'),
    "0205": ("Kết quả phúc tra",
        'Đơn vị phúc tra|'
        'Kết luận phúc tra|'
        'Tham chiếu phiếu khám'),
    "0301": ("Đơn xin tạm hoãn hoặc đơn tình nguyện",
        'Mẫu đơn|'
        'Kính gửi|'
        'Trường hợp tạm hoãn|'
        'Ngày và nơi cấp căn cước|'
        'Lý do hoặc nguyện vọng|'
        'Tài liệu kèm theo|'
        'Cam kết|'
        'Tình trạng tiếp nhận|'
        'Sức khỏe hiện tại|'
        'Hoàn cảnh gia đình'),
    "0302": ("Đề nghị của Hội đồng",
        'Hồ sơ tham chiếu|'
        'Đề nghị đã xác nhận|'
        'Nơi nhận'),
    "0303": ("Quyết định của cấp tỉnh",
        'Hồ sơ đề nghị|'
        'Nội dung quyết định|'
        'Ngày hiệu lực|'
        f'{EXEMPT_REASON}'),
    "0304": ("Xác minh lý lịch",
        'Cơ quan xác minh|'
        'Nội dung xác nhận|'
        f'{POLITICAL_RESULT}'),
    "0305": ("Biên bản xét duyệt của Hội đồng",
        'Kết quả đã xác nhận|'
        'Nội dung biên bản'),
    "0401": ("Danh sách được cấp tỉnh phê duyệt",
        'Kỳ nghiệp vụ|'
        'Nội dung phê duyệt'),
    "0402": ("Lệnh gọi nhập ngũ",
        'Căn cứ|'
        'Thời gian có mặt|'
        'Địa điểm|'
        'Nơi làm việc|'
        'Họ tên cha|'
        'Họ tên mẹ|'
        'Nơi nhận'),
    "0403": ("Biên bản giao nhận và tình trạng phục vụ",
        'Số lệnh liên quan|'
        'Ngày sự kiện|'
        'Tình trạng xác nhận|'
        'Đơn vị nhận|Dự kiến xuất ngũ theo văn bản'),
    "0404": ("Lệnh gọi bổ sung",
        'Số lệnh liên quan|'
        'Căn cứ|'
        'Thời gian có mặt|'
        'Địa điểm|'
        'Nơi làm việc|'
        'Họ tên cha|'
        'Họ tên mẹ|'
        'Nơi nhận'),
}

# Bảng 2.7. Mã ba cấp phân biệt hai đơn tại URL 03.01.
TRANSFERS = {
    "0101": ("01.01.01", "Kế hoạch của Chỉ huy trưởng", "Chủ tịch UBND cấp xã"),
    "0102": ("01.01.02", "Quyết định gọi đăng ký của Chủ tịch UBND cấp xã", "Giấy triệu tập gửi công dân"),
    "0103": ("01.01.03", "Hồ sơ công dân và chứng nhận của cơ quan đăng ký", "Giấy chứng nhận gửi công dân"),
    "0104": ("01.01.04", "Khai báo bổ sung và xác nhận cư trú", "Hồ sơ công dân"),
    "0105": ("01.01.05", "Yêu cầu rà soát, quyết định của cơ quan có thẩm quyền", "Chỉ huy trưởng"),
    "0201": ("02.02.01", "Quyết định gọi sơ tuyển của Chủ tịch UBND cấp xã", "Giấy triệu tập gửi công dân"),
    "0202": ("02.02.02", "Tự khai của công dân và kết luận của tổ sơ tuyển", "Hồ sơ sức khỏe"),
    "0203": ("02.02.03", "Quyết định gọi khám của Chủ tịch UBND cấp xã", "Giấy triệu tập gửi công dân"),
    "0204": ("02.02.04", "Kết luận của hội đồng khám sức khỏe", "Hồ sơ sức khỏe"),
    "0205": ("02.02.05", "Kết quả phúc tra do đơn vị cung cấp", "Hồ sơ sức khỏe"),
    "0301": ("01.03.01 / 03.03.01", "Đơn và tài liệu do công dân nộp", "Hồ sơ tình nguyện hoặc tạm hoãn"),
    "0302": ("03.03.02", "Đề nghị đã xác nhận của Hội đồng NVQS cấp xã", "Hội đồng NVQS cấp tỉnh"),
    "0303": ("03.03.03", "Quyết định đã ban hành của cấp tỉnh", "Hồ sơ xét duyệt và hồ sơ công dân"),
    "0304": ("03.03.04", "Xác nhận lý lịch của cơ quan có trách nhiệm", "Hồ sơ lý lịch"),
    "0305": ("03.03.05", "Biên bản xét duyệt đã được Hội đồng xác nhận", "Hồ sơ xét duyệt và báo cáo đủ điều kiện nhập ngũ"),
    "0401": ("04.04.01", "Danh sách đã được cấp tỉnh phê duyệt", "Hồ sơ đợt tuyển quân"),
    "0402": ("04.04.02", "Quyết định đã ban hành của Chủ tịch UBND cấp xã", "Lệnh gọi gửi công dân"),
    "0403": ("04.04.03", "Biên bản giao nhận, xác nhận thực tế của đơn vị", "Hồ sơ công dân và báo cáo tình hình tại ngũ"),
    "0404": ("04.04.02", "Lệnh bổ sung đã ban hành", "Lệnh gọi gửi công dân"),
}
