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
from collections import deque
from urllib.parse import urlparse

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
    _instance = None
    _instance_lock = threading.Lock()
    default_limit = 30
    default_window = 60

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._instance_lock:
                if not cls._instance:
                    cls._instance = object.__new__(cls)
                    cls._instance._init_instance()
        return cls._instance

    def _init_instance(self):
        self._lock = threading.Lock()
        self._domain_limits = {}
        self._request_records = {}

    def set_limit(self, domain, limit, window=60):
        with self._lock:
            self._domain_limits[domain] = (limit, window)

    def get_domain(self, url):
        parsed = urlparse(url)
        return parsed.netloc

    def check_and_record(self, url):
        domain = self.get_domain(url)
        now = time.time()
        
        with self._lock:
            limit, window = self._domain_limits.get(domain, (self.default_limit, self.default_window))
            
            if domain not in self._request_records:
                self._request_records[domain] = deque()
            
            records = self._request_records[domain]
            
            while records and now - records[0] > window:
                records.popleft()
            
            if len(records) >= limit:
                wait_time = records[0] + window - now
                return wait_time
            
            records.append(now)
            return 0

    @classmethod
    def set_default_limit(cls, limit, window=60):
        cls.default_limit = limit
        cls.default_window = window


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self._rate_limiter = RateLimiter()

    def request(self, method='get', url=None, times=3, retry_wait_time=1588, proxies=None, wait_time=None, **kwargs):
        """
        简单封装的请求，参考requests，增加循环次数和次数之间的等待时间
        :param proxies: 代理配置
        :param method: 请求方法： get；post
        :param url: url
        :param times: 次数，int
        :param retry_wait_time: 重试等待时间，毫秒
        :param wait_time: 等待时间：毫秒；表示每个请求的间隔时间，在请求之前等待sleep，主要用于防止请求太频繁的限制。
        :param kwargs: 其它 requests 参数，用法相同
        :return: res
        """
        if url:
            wait_seconds = self._rate_limiter.check_and_record(url)
            if wait_seconds > 0:
                time.sleep(wait_seconds)
        
        proxies = self.__get_proxies(proxies)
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

    @staticmethod
    def set_rate_limit(domain, limit, window=60):
        RateLimiter().set_limit(domain, limit, window)

    @staticmethod
    def set_default_rate_limit(limit, window=60):
        RateLimiter.set_default_limit(limit, window)


sun_requests = SunRequests()
