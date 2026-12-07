"""Механика DGP: чистые функции без чисел по умолчанию (specs/AI-22.md, AI-22b).

Все параметры модели — аргументы; генератор `rng` передаёт вызывающий (именованный поток пака).
Модель: y_ij = mu + u_j + theta_j * T_j + e_ij, u_j ~ N(0, sigma_u^2), e_ij ~ N(0, sigma_e^2),
ICC = sigma_u^2 / (sigma_u^2 + sigma_e^2) — на шкале отдельного наблюдения, до округления.
"""
import numpy as np


def unit_ids(prefix, n, width):
    """Идентификаторы `<prefix><номер>` с нумерацией с 1, номер дополнен нулями до `width`."""
    return np.array([f"{prefix}{i:0{width}d}" for i in range(1, n + 1)], dtype=object)


def cluster_sizes(rng, k, mean, cv, min_size):
    """Размеры кластеров: max(min_size, round(LogNormal(μ, σ))), σ = sqrt(ln(1 + cv²)), μ = ln(mean) − σ²/2.

    E[LogNormal] = mean, но усечение снизу и округление сдвигают реализованное среднее вверх
    и уменьшают CV: реализованные m̄ и CV пишет в истину пак.
    """
    sigma = np.sqrt(np.log(1 + cv ** 2))
    mu = np.log(mean) - sigma ** 2 / 2
    return np.maximum(min_size, np.round(rng.lognormal(mu, sigma, k))).astype(int)


def icc_to_sigma_u(icc, sigma_e):
    """σ_u = σ_e·sqrt(icc / (1 − icc)); допустимо 0 ≤ icc < 1."""
    if not 0 <= icc < 1:
        raise ValueError(f"icc вне [0, 1): {icc}")
    return float(sigma_e * np.sqrt(icc / (1 - icc)))


def cluster_effects(rng, k, sigma_u):
    """Случайные эффекты кластеров u_j ~ N(0, σ_u²)."""
    return rng.normal(0, sigma_u, k)


def balanced_assignment(rng, k, n_treat):
    """Ровно `n_treat` истинных из `k`: случайная перестановка (полная рандомизация)."""
    if not 0 <= n_treat <= k:
        raise ValueError(f"n_treat вне [0, k]: {n_treat}, k = {k}")
    return rng.permutation(np.arange(k) < n_treat)


def cluster_treatment_effects(rng, k, theta, tau):
    """θ_j = θ + τ·v_j, v_j ~ N(0, 1). При τ = 0 поток не тратится: возвращается константа θ."""
    if tau == 0:
        return np.full(k, float(theta))
    return theta + tau * rng.normal(0, 1, k)


def normal_outcomes(rng, sizes, mu, u, effect_j, treated, sigma_e, decimals):
    """Наблюдения по кластерам: (cluster_index, y), y = mu + u_j + effect_j·T_j + e, округление до `decimals`."""
    sizes = np.asarray(sizes)
    cluster_index = np.repeat(np.arange(len(sizes)), sizes)
    e = rng.normal(0, sigma_e, int(sizes.sum()))
    t = np.asarray(treated, dtype=float)
    y = mu + np.asarray(u)[cluster_index] + np.asarray(effect_j)[cluster_index] * t[cluster_index] + e
    return cluster_index, np.round(y, decimals)


def pre_period_outcomes(rng, sizes, mu, u, sigma_e, decimals):
    """Пред-период: те же u_j, свежий шум, без эффекта. `rng` — только `stream(seed, "pre")` (DL-10)."""
    sizes = np.asarray(sizes)
    cluster_index = np.repeat(np.arange(len(sizes)), sizes)
    e = rng.normal(0, sigma_e, int(sizes.sum()))
    return cluster_index, np.round(mu + np.asarray(u)[cluster_index] + e, decimals)
