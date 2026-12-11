"""版本号与版本比较的唯一来源。

不负责：不做更新下载、不弹窗。
调用方：全部模块"""

import re


APP_TITLE = "SteamNeko  v1.2"



# ---------------------------------------------------------------- 更新配置 ----
# 对外发布版本（设置页与检查更新显示）。Gitee 上的 version.json 里 version 字段
# 比它大就提醒用户更新。发版时只改这里一个数字即可。
APP_VERSION = "1.2"




def parse_version(text):
    """把 'v1.2.0' / '1.2' 拆成可比较的整数元组 (1,2,0)。"""
    nums = re.findall(r"\d+", str(text or ""))
    return tuple(int(n) for n in nums) if nums else (0,)




def version_newer(remote, local=None):
    """remote 是否比 local 新。local 默认本机 APP_VERSION。"""
    return parse_version(remote) > parse_version(local or APP_VERSION)
