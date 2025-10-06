import requests
import time

BASE_URL = "http://challenge.z2o.cloud/challenges"
# ★ここに自分のニックネーム（1〜16文字）を入力してください
NICKNAME = "chouTest001"

# 粗い待機から sleep に切り替える境界 (ms)
COARSE_THRESHOLD_MS = 80
# 細かい sleep へ移行する境界 (ms)
FINE_THRESHOLD_MS = 6
# PUT 実行時に持たせる先行マージン (ms)
LEAD_MS = 88


def main():
    with requests.Session() as session:
        # 同じHTTP接続を使い
        session.headers.update({"Connection": "keep-alive"})

        # 1. チャレンジ開始 (POST)
        res = session.post(f"{BASE_URL}?nickname={NICKNAME}")
        data = res.json()
        challenge_id = data["id"]
        next_time = data["actives_at"]

        print(f"チャレンジ開始: id={challenge_id}, 最初の呼出予定={next_time}")

        # 2. actives_at の指示に従って次の PUT タイミングを待つ
        while True:
            # actives_at から指定されるリードタイムを先に控えておく
            target_time = next_time - LEAD_MS

            # 多段待機で指定時刻の直前まで進める
            while True:
                now_ms = time.time_ns() // 1_000_000
                diff_to_target = target_time - now_ms
                #print("diff:" , diff_to_target)
                if diff_to_target <= 0:
                    break

                if diff_to_target > COARSE_THRESHOLD_MS:
                    sleep_ms = diff_to_target - COARSE_THRESHOLD_MS
                    time.sleep(sleep_ms / 1000.0)
                    continue

                if diff_to_target > FINE_THRESHOLD_MS:
                    # 最後の 10ms 付近は 1ms 粒度で刻みながら近づく
                    time.sleep(0.001)
                    continue

            # 残りわずかな差分は忙等で埋める
            while time.time_ns() // 1_000_000 < target_time:
                pass

            # 呼出実行 (PUT)
            send_start_wall_ms = time.time_ns() // 1_000_000
            send_diff = send_start_wall_ms - next_time
            print(f"send-start diff: {send_diff} ms")


            send_start_ns = time.perf_counter_ns()
            res = session.put(
                BASE_URL,
                headers={"X-Challenge-Id": challenge_id},
            )
            elapsed_ms = (time.perf_counter_ns() - send_start_ns) / 1_000_000
            data = res.json()
            #print(f"data: {data}")
            print(f"PUT duration: {elapsed_ms:.3f} ms")

            # チャレンジ終了判定
            if "result" in data:
                print("チャレンジ終了 ✅")
                print("呼出回数:", data["result"]["attempts"])
                print("応募キーワードURL:", data["result"]["url"])
                break

            # 次の呼出予定時刻を更新
            next_time = data["actives_at"]
            total_diff = data.get("total_diff")
            print(f"次の呼出予定={next_time}, 累積誤差={total_diff} ms")


if __name__ == "__main__":
    main()
