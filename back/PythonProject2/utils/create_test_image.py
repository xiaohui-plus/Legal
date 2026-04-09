from PIL import Image, ImageDraw, ImageFont

# 创建一个简单的测试图片
image = Image.new('RGB', (200, 100), color='white')
draw = ImageDraw.Draw(image)

# 添加一些文字
try:
    font = ImageFont.truetype("arial.ttf", 20)
except:
    font = ImageFont.load_default()

draw.text((10, 20), "Test Text", font=font, fill='black')
draw.text((10, 50), "证据测试", font=font, fill='black')

# 保存图片
image.save('test_image.png')
print("测试图片创建成功")
