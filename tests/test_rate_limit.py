# -*- coding: utf-8 -*-
"""
测试频率限制功能
"""
import time
from adata.common.utils import sunrequests

# 获取sun_requests实例
requests = sunrequests.sun_requests


def test_rate_limit():
    """测试频率限制功能"""
    print("=" * 50)
    print("测试1: 验证频率限制基本功能")
    print("=" * 50)

    # 设置测试频率：每分钟5次
    test_domain = "httpbin.org"
    requests.set_rate_limit(test_domain, 5)
    print(f"设置 {test_domain} 的频率限制为每分钟5次")

    url = "https://httpbin.org/get"

    start_time = time.time()
    for i in range(6):
        try:
            res = requests.request('get', url, timeout=10)
            elapsed = time.time() - start_time
            print(f"请求 {i+1}: status={res.status_code}, 累计耗时={elapsed:.2f}s")
        except Exception as e:
            print(f"请求 {i+1} 失败: {e}")

    total_time = time.time() - start_time
    print(f"\n6次请求总耗时: {total_time:.2f}s")
    print(f"预期：前5次快速完成，第6次需要等待约60秒")


def test_default_rate_limit():
    """测试全局默认频率限制"""
    print("\n" + "=" * 50)
    print("测试2: 验证全局默认频率限制")
    print("=" * 50)

    # 设置全局默认限制为每分钟3次
    requests.set_default_rate_limit(3)
    print("设置全局默认频率限制为每分钟3次")

    # 使用一个新域名测试（未单独设置限制的域名）
    url = "https://httpbin.org/ip"

    start_time = time.time()
    for i in range(4):
        try:
            res = requests.request('get', url, timeout=10)
            elapsed = time.time() - start_time
            print(f"请求 {i+1}: status={res.status_code}, 累计耗时={elapsed:.2f}s")
        except Exception as e:
            print(f"请求 {i+1} 失败: {e}")

    total_time = time.time() - start_time
    print(f"\n4次请求总耗时: {total_time:.2f}s")


def test_rate_limit_param():
    """测试通过参数设置频率限制"""
    print("\n" + "=" * 50)
    print("测试3: 验证通过参数设置频率限制")
    print("=" * 50)

    url = "https://httpbin.org/user-agent"

    # 通过参数设置该URL域名的频率限制为每分钟2次
    start_time = time.time()
    for i in range(3):
        try:
            # 第一次请求时设置频率限制
            res = requests.request('get', url, timeout=10, rate_limit=2 if i == 0 else None)
            elapsed = time.time() - start_time
            print(f"请求 {i+1}: status={res.status_code}, 累计耗时={elapsed:.2f}s")
        except Exception as e:
            print(f"请求 {i+1} 失败: {e}")

    total_time = time.time() - start_time
    print(f"\n3次请求总耗时: {total_time:.2f}s")


if __name__ == "__main__":
    print("开始测试频率限制功能...")
    print("注意：这些测试需要网络连接，并且可能需要一些时间完成")

    # 运行测试
    test_rate_limit()
    test_default_rate_limit()
    test_rate_limit_param()

    print("\n" + "=" * 50)
    print("测试完成!")
    print("=" * 50)
