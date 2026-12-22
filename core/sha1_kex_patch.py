# -*- coding: utf-8 -*-
"""
给 paramiko 5.x 补回 SHA1 兼容支持（KEX + Host Key + Pubkey）。

paramiko 5.0+ 出于安全考虑彻底移除了基于 SHA1 的 SSH 算法：
  KEX:    diffie-hellman-group-exchange-sha1
  Host:   ssh-rsa（RSA + SHA1 主机密钥签名）
  PubKey: ssh-rsa（RSA + SHA1 用户公钥签名）

但大量老旧的华为/H3C/锐捷/思科交换机固件仍只支持这些算法，
导致 paramiko 连接报：
  "Incompatible ssh peer (no acceptable kex algorithm)"
  "Incompatible ssh peer (no acceptable host key)"

本模块通过 monkey-patch 把 SHA1 版算法加回 paramiko.transport。
启用后优先仍走 SHA2，SHA1 只当 fallback。

用法：
    from core.sha1_kex_patch import enable_sha1_kex
    enable_sha1_kex()  # 在任何 paramiko 连接创建之前调用
"""

import hashlib

import paramiko.transport as _t
from cryptography.hazmat.primitives import hashes as _hashes
from paramiko.rsakey import RSAKey
from paramiko.kex_gex import KexGexSHA256


# ---------- SHA1 版 diffie-hellman-group-exchange-sha1 ----------

class KexGexSHA1(KexGexSHA256):
    """复用 SHA256 版 GEX 的全部逻辑，只把 name/hash_algo 换成 SHA1。"""
    name = "diffie-hellman-group-exchange-sha1"
    hash_algo = hashlib.sha1


# ---------- patch 入口 ----------

_PATCHED = False
_ORIG_HASHES = None


def enable_sha1_kex():
    """向 paramiko 注入 SHA1 KEX + ssh-rsa host key 支持。幂等。"""
    global _PATCHED, _ORIG_HASHES
    if _PATCHED:
        return

    # --- 1. KEX: 注册 SHA1 GEX，追加到首选末尾 ---
    _t.Transport._kex_info.setdefault("diffie-hellman-group-exchange-sha1", KexGexSHA1)
    if "diffie-hellman-group-exchange-sha1" not in _t.Transport._preferred_kex:
        _t.Transport._preferred_kex = (
            _t.Transport._preferred_kex + ("diffie-hellman-group-exchange-sha1",)
        )

    # --- 2. Host Key: 把 ssh-rsa 加回 _key_info 和 _preferred_keys ---
    # RSAKey 类本身就是为 ssh-rsa 设计的（name="ssh-rsa"），只是 paramiko 5.x
    # 把它从首选列表和 _key_info 字典里删掉了
    _t.Transport._key_info.setdefault("ssh-rsa", RSAKey)
    _t.Transport._key_info.setdefault("ssh-rsa-cert-v01@openssh.com", RSAKey)
    if "ssh-rsa" not in _t.Transport._preferred_keys:
        _t.Transport._preferred_keys = (
            ("ssh-rsa",) + _t.Transport._preferred_keys  # ssh-rsa 放最前优先匹配
        )

    # --- 3. RSAKey.HASHES 里补上 ssh-rsa → SHA1 映射 ---
    # 注意：paramiko 的 HASHES 存的是 cryptography 的算法“类”，
    # verify_ssh_sig() 里会 HASHES[alg]() 实例化后交给 key.verify()。
    # 这里必须用 hashes.SHA1，不能用 hashlib.sha1（否则报
    # TypeError: Expected instance of hashes.HashAlgorithm）
    if _ORIG_HASHES is None:
        _ORIG_HASHES = dict(RSAKey.HASHES)
    RSAKey.HASHES.setdefault("ssh-rsa", _hashes.SHA1)
    RSAKey.HASHES.setdefault("ssh-rsa-cert-v01@openssh.com", _hashes.SHA1)

    # --- 4. PubKey 认证也一起补上 ---
    _t.Transport._key_info.setdefault("ssh-rsa", RSAKey)
    if "ssh-rsa" not in _t.Transport._preferred_pubkeys:
        _t.Transport._preferred_pubkeys = (
            ("ssh-rsa",) + _t.Transport._preferred_pubkeys
        )

    _PATCHED = True


def is_patched():
    return _PATCHED
