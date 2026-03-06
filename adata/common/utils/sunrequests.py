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
    """频率限制器，按域名限制每分钟请求次数"""
    _instance_lock = threading.Lock()
    _instance = None
    _default_limit = 30
    _domain_limits = {}
    _domain_requests = {}
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._instance_lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def set_default_limit(cls, limit):
        """设置默认每分钟请求次数"""
        cls._default_limit = limit

    @classmethod
    def set_domain_limit(cls, domain, limit):
        """设置特定域名的每分钟请求次数"""
        cls._domain_limits[domain] = limit

    @classmethod
    def get_domain_limit(cls, domain):
        """获取域名的请求限制"""
        return cls._domain_limits.get(domain, cls._default_limit)

    @classmethod
    def acquire(cls, url):
        """获取请求许可，若超过限制则等待"""
        parsed = urlparse(url)
        domain = parsed.netloc
        
        with cls._lock:
            now = time.time()
            one_minute_ago = now - 60
            
            if domain not in cls._domain_requests:
                cls._domain_requests[domain] = []
            
            requests = cls._domain_requests[domain]
            requests = [t for t in requests if t > one_minute_ago]
            cls._domain_requests[domain] = requests
            
            limit = cls.get_domain_limit(domain)
            if len(requests) >= limit:
                wait_time = requests[0] - one_minute_ago
                time.sleep(wait_time)
                cls.acquire(url)
                return
            
            requests.append(now)


class SunRequests(object):
    def __init__(self, sun_proxy: SunProxy = None) -> None:
        super().__init__()
        self.sun_proxy = sun_proxy
        self.rate_limiter = RateLimiter()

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
        # 频率限制检查
        self.rate_limiter.acquire(url)
        
        # 1. 获取设置代理
        proxies = self.__get_proxies(proxies)
        # 2. 请求数据结果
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


sun_requests = SunRequests()
rate_limiter = RateLimiter()
