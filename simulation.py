# simulation.py
# Simulasi antrean restoran: Kasir (order&bayar) + Dapur (masak)
# Return:
#   df  : log pelanggan (arrival/start/end/wait)
#   qdf : log antrean per waktu (queue monitor)
#   summary : ringkasan metrik (avg wait, utilization, dll)

import simpy
import random
import pandas as pd


def _queue_monitor(env, cashier, kitchen, qlog, sample_every=1):
    """Catat panjang antrean dan jumlah yang sedang dilayani tiap sample_every menit."""
    while True:
        qlog.append({
            "time": env.now,
            "cashier_queue": len(cashier.queue),
            "cashier_in_service": cashier.count,
            "kitchen_queue": len(kitchen.queue),
            "kitchen_in_service": kitchen.count,
        })
        yield env.timeout(sample_every)


def _customer(env, name, cashier, kitchen, log,
              cashier_time_fn, cook_time_fn,
              util_tracker):
    arrive = env.now

    # --- Tahap 1: Kasir ---
    with cashier.request() as req:
        yield req
        start_cashier = env.now
        cashier_service = float(cashier_time_fn())
        yield env.timeout(cashier_service)
        end_cashier = env.now

    util_tracker["cashier_busy"] += cashier_service

    # --- Tahap 2: Dapur ---
    with kitchen.request() as req2:
        yield req2
        start_kitchen = env.now
        cook_service = float(cook_time_fn())
        yield env.timeout(cook_service)
        end_kitchen = env.now

    util_tracker["kitchen_busy"] += cook_service

    # --- Logging ---
    log.append({
        "customer": name,
        "arrival_time": arrive,

        "start_cashier": start_cashier,
        "end_cashier": end_cashier,

        "start_kitchen": start_kitchen,
        "end_kitchen": end_kitchen,

        "wait_cashier": start_cashier - arrive,
        "wait_kitchen": start_kitchen - end_cashier,
        "total_wait": (start_cashier - arrive) + (start_kitchen - end_cashier),

        "time_in_system": end_kitchen - arrive,
    })


def _customer_generator(env, cashier, kitchen, log,
                        interarrival_fn, cashier_time_fn, cook_time_fn,
                        util_tracker):
    i = 0
    while True:
        yield env.timeout(float(interarrival_fn()))
        i += 1
        env.process(_customer(env, f"C{i}", cashier, kitchen, log,
                              cashier_time_fn, cook_time_fn,
                              util_tracker))


def run_simulation(sim_time=1000,
                   cashier_cap=1,
                   kitchen_cap=1,
                   mean_interarrival=5,
                   sample_every=1,
                   seed=42,
                   cashier_service_min=1,
                   cashier_service_max=3,
                   cook_time=10):
    """
    Jalankan simulasi DES dengan SimPy.

    Parameters
    ----------
    sim_time : int/float
        Durasi simulasi (menit).
    cashier_cap : int
        Kapasitas kasir.
    kitchen_cap : int
        Kapasitas dapur.
    mean_interarrival : float
        Rata-rata selang kedatangan pelanggan (menit), eksponensial.
    sample_every : int
        Interval pencatatan antrean untuk qdf (menit).
    seed : int
        Seed random.
    cashier_service_min/max : float
        Range uniform waktu layanan kasir.
    cook_time : float
        Waktu masak (menit). Default konstan 10.

    Returns
    -------
    df : pandas.DataFrame
        Log pelanggan.
    qdf : pandas.DataFrame
        Log antrean (queue length) sepanjang waktu.
    summary : dict
        Ringkasan metrik.
    """
    # --- Validasi ringan ---
    if sim_time <= 0:
        raise ValueError("sim_time harus > 0")
    if cashier_cap < 1 or kitchen_cap < 1:
        raise ValueError("cashier_cap dan kitchen_cap harus >= 1")
    if mean_interarrival <= 0:
        raise ValueError("mean_interarrival harus > 0")
    if sample_every < 1:
        raise ValueError("sample_every harus >= 1")
    if cashier_service_min <= 0 or cashier_service_max <= 0:
        raise ValueError("cashier_service_min/max harus > 0")
    if cashier_service_max < cashier_service_min:
        raise ValueError("cashier_service_max harus >= cashier_service_min")
    if cook_time <= 0:
        raise ValueError("cook_time harus > 0")

    random.seed(int(seed))

    env = simpy.Environment()
    cashier = simpy.Resource(env, capacity=int(cashier_cap))
    kitchen = simpy.Resource(env, capacity=int(kitchen_cap))

    # --- Distribusi ---
    # Eksponensial dengan mean = mean_interarrival
    interarrival_fn = lambda: random.expovariate(1.0 / float(mean_interarrival))
    cashier_time_fn = lambda: random.uniform(float(cashier_service_min), float(cashier_service_max))
    cook_time_fn = lambda: float(cook_time)  # konstan sesuai studi kasus

    # --- Logging ---
    log = []
    qlog = []
    util_tracker = {"cashier_busy": 0.0, "kitchen_busy": 0.0}

    # --- Proses utama ---
    env.process(_customer_generator(env, cashier, kitchen, log,
                                    interarrival_fn, cashier_time_fn, cook_time_fn,
                                    util_tracker))
    env.process(_queue_monitor(env, cashier, kitchen, qlog, sample_every=int(sample_every)))

    env.run(until=float(sim_time))

    df = pd.DataFrame(log)
    qdf = pd.DataFrame(qlog)

    # --- Utilization ---
    cashier_util = util_tracker["cashier_busy"] / (float(sim_time) * int(cashier_cap))
    kitchen_util = util_tracker["kitchen_busy"] / (float(sim_time) * int(kitchen_cap))

    summary = {
        "customers_served": int(len(df)),
        "avg_wait_cashier": float(df["wait_cashier"].mean()) if len(df) else 0.0,
        "avg_wait_kitchen": float(df["wait_kitchen"].mean()) if len(df) else 0.0,
        "avg_total_wait": float(df["total_wait"].mean()) if len(df) else 0.0,
        "avg_time_in_system": float(df["time_in_system"].mean()) if len(df) else 0.0,
        "cashier_utilization": float(cashier_util),
        "kitchen_utilization": float(kitchen_util),
    }

    return df, qdf, summary
