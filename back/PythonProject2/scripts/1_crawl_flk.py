import time
import random
from pathlib import Path
from DrissionPage import ChromiumPage

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)


def auto_download_turbo():
    """自动下载法律法规数据（极速模式）"""
    # --- 从配置读取参数 ---
    download_path = Path(get_config('crawler.download_path', './laws_packages'))
    download_path.mkdir(parents=True, exist_ok=True)
    
    target_url = get_config('crawler.target_url', 'https://flk.npc.gov.cn/search')
    page_wait_time = get_config('crawler.page_wait_time', [1.5, 2.5])
    timeout = get_config('crawler.timeout', 10)
    max_pages = get_config('crawler.max_pages', 0)  # 0表示不限制

    logger.info(f"📂 保存路径: {download_path}")
    logger.info("⚡ 极速模式已启动 (注意：如有验证码请手动暂停处理)")

    # --- 初始化 ---
    try:
        page = ChromiumPage()
        page.set.download_path(str(download_path))
        logger.info("浏览器初始化成功")
    except Exception as e:
        logger.error(f"浏览器初始化失败: {e}")
        raise

    # 极速加载策略
    if 'flk.npc.gov.cn' not in page.url:
        try:
            page.get(target_url)
            page.wait.ele('text:全选', timeout=timeout)
            logger.info(f"成功访问目标网站: {target_url}")
        except Exception as e:
            logger.error(f"访问目标网站失败: {e}")
            raise

    current_page = 1

    while True:
        # 检查是否达到最大页数限制
        if max_pages > 0 and current_page > max_pages:
            logger.info(f"已达到最大页数限制: {max_pages}")
            break
            
        logger.info(f"🔄 [Page {current_page}]")

        try:
            # 使用 JS 瞬移到顶部
            page.run_js('window.scrollTo(0, 0)')

            # 极速勾选
            check_all = page.ele('text:全选', timeout=2)
            if check_all:
                check_all.click(by_js=True)
                logger.debug("√全选")
            else:
                logger.warning("❌无全选按钮")

            # 极速下载
            download_btn = page.ele('text:批量下载', timeout=1)
            if download_btn:
                download_btn.click(by_js=True)
                logger.debug("⬇️下载")

            # JS 瞬移到底部
            page.run_js('window.scrollTo(0, document.body.scrollHeight)')

            # 锚点定位
            goto_text = page.ele('text:前往', timeout=2)

            if goto_text:
                pagination_container = goto_text.parent('tag:div')
                if not pagination_container:
                    pagination_container = page.ele('.el-pagination')

                if pagination_container:
                    all_buttons = pagination_container.eles('tag:button')

                    if all_buttons:
                        next_btn = all_buttons[-1]

                        # 检查禁用
                        if next_btn.attr('disabled') is not None:
                            logger.info("🏁 完成！已到最后一页。")
                            break

                        # JS 点击翻页
                        page.run_js('arguments[0].click()', next_btn)
                        logger.info("👉翻页成功")

                        current_page += 1

                        wait_time = random.uniform(page_wait_time[0], page_wait_time[1])
                        logger.debug(f"等待 {wait_time:.2f} 秒...")
                        time.sleep(wait_time)

                    else:
                        logger.error("❌ 异常：无按钮")
                        break
                else:
                    logger.error("❌ 异常：无分页容器")
                    break
            else:
                logger.warning("❌ 异常：未加载到底部")
                page.run_js('window.scrollTo(0, document.body.scrollHeight)')
                time.sleep(1)

        except Exception as e:
            logger.error(f"处理页面时出错: {e}", exc_info=True)
            time.sleep(2)

    logger.info("🎉 任务结束")


if __name__ == "__main__":
    try:
        logger.info("=" * 50)
        logger.info("法律法规数据爬虫启动")
        logger.info("=" * 50)
        auto_download_turbo()
    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        logger.error(f"程序异常退出: {e}", exc_info=True)
