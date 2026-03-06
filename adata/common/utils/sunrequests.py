# -*- coding: utf-8 -*-
"""
代理:https://jahttp.zhimaruanjian.com/getapi/

@desc: adata 请求工具类
@author: 1nchaos
@time:2023/3/30
@log: 封装请求次数
"""

import threading
import time
from urllib.parse import urlparse
from collections import defaultdict

import requests


class SunProxy(object):
    _data = {}
    _instance_lock = threading.Lock()

    def __init__(self):
        pass

    def __new__(cls, *args, **kwargs):
        if not hasattr(SunProxy, "_instance"):
            with SunProxy._instance_lock:
                if not hasattr(SunProxy, "_instance"):
                    SunProxy._instance = object.__new__(cls)

    @classmethod
    def set(cls, key, value):
        cls._data[key] = value

    @classmethod
    def get(cls, key):
        return cls._data.get(key)

    @classmethod
    def delete(cls, key):
        if key in cls._data:
            del cls._data[key]


class RateLimiter:
    """
    频率限制器：按域名限制请求频率
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        # 默认每分钟30次请求
        self._default_limit = 30
        # 时间窗口（秒）
        self._window = 60
        # 存储每个域名的限制配置
        self._limits = {}
        # 存储每个域名的请求记录 {domain: [(timestamp, count), ...]}
        self._records = defaultdict(list)
        # 锁保护
        self._locks = defaultdict(threading.Lock)

    def set_rate_limit(self, domain: str, limit: int):
        """
        设置指定域名的频率限制
        :param domain: 域名，如 'eastmoney.com'
        :param limit: 每分钟最大请求次数
        """
        self._limits[domain] = limit

    def set_default_rate_limit(self, limit: int):
        """
        设置全局默认频率限制
        :param limit: 每分钟最大请求次数
        """
        self._default_limit = limit

    def get_rate_limit(self, domain: str) -> int:
        """
        获取指定域名的频率限制
        """
        return self._limits.get(domain, self._default_limit)

    def acquire(self, url: str):
        """
        获取请求许可，如果超过频率限制则等待
        :param url: 请求URL
        """
        domain = self._extract_domain(url)
        limit = self.get_rate_limit(domain)

        with self._locks[domain]:
            now = time.time()
            # 清理过期的记录（超过60秒的）
            cutoff = now - self._window
            self._records[domain] = [t for t in self._records[domain] if t > cutoff]

            # 检查是否超过限制
            if len(self._records[domain]) >= limit:
                # 计算需要等待的时间
                oldest = min(self._records[domain])
                wait_time = self._window - (now - oldest)
                if wait_time > 0:
                    time.sleep(wait_time)
                    # 重新清理并检查
                    now = time.time()
                    cutoff = now - self._window
                    self._records[domain] = [t for t in self._records[domain] if t > cutoff]

            # 记录本次请求
            self._records[domain].append(time.time())

    def _extract_domain(self, url: str) -> str:
        """
        从URL中提取域名
        """
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except Exception:
            return url


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self._rate_limiter = RateLimiter()

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None,
                rate_limit=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param rate_limit: 频率限制：每分钟最大请求次数，None表示使用默认配置
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        # 1. 应用频率限制
        if rate_limit is not None and url:
            domain = self._rate_limiter._extract_domain(url)
            self._rate_limiter.set_rate_limit(domain, rate_limit)
        if url:
            self._rate_limiter.acquire(url)

        # 2. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 3. 请求数据结果
        res = None
        for i in range(times):
            if wait_time:
                time.sleep(wait_time / 1000)
            res = requests.request(method=method, url=url, proxies=proxies, **kwargs)
            if res.status_code in (200, 404):
                return res
            time.sleep(retry_wait_time / 1000)
            if i == times - 1:
                return res
        return res

    def set_rate_limit(self, domain: str, limit: int):
        """
        设置指定域名的频率限制
        :param domain: 域名，如 'eastmoney.com'
        :param limit: 每分钟最大请求次数
        """
        self._rate_limiter.set_rate_limit(domain, limit)

    def set_default_rate_limit(self, limit: int):
        """
        设置全局默认频率限制
        :param limit: 每分钟最大请求次数，默认30
        """
        self._rate_limiter.set_default_rate_limit(limit)

    def __get_proxies(self, proxies):
        """
        获取代理配置
        """
        if proxies is None:
            proxies = {}
        is_proxy = SunProxy.get('is_proxy')
        ip = SunProxy.get('ip')
        proxy_url = SunProxy.get('proxy_url')
        if not ip and is_proxy and proxy_url:
            ip = requests.get(url=proxy_url).text.replace('\r\n', '') \
                .replace('\r', '').replace('\n', '').replace('\t', '')
        if is_proxy and ip:
            proxies = {'https': f"http://{ip}", 'http': f"http://{ip}"}
        return proxies


sun_requests = SunRequests()
