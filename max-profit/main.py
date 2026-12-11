import argparse


BUILDINGS = (
    (5, 1500),  # Theatre
    (4, 1000),  # Pub
    (10, 2000),  # Commercial park
)


def max_profit(time_limit: int) -> tuple[int, list[tuple[int, int, int]]]:
    if time_limit < 0:
        raise ValueError("time limit must be non-negative")

    earnings = [0] * (time_limit + 1)
    plans = [{(0, 0, 0)} for _ in range(time_limit + 1)]

    for time in range(1, time_limit + 1):
        for building, (duration, rate) in enumerate(BUILDINGS):
            remaining = time - duration
            if remaining < 0:
                continue

            total = rate * remaining + earnings[remaining]
            if total < earnings[time]:
                continue
            if total > earnings[time]:
                earnings[time] = total
                plans[time].clear()

            for plan in plans[remaining]:
                counts = list(plan)
                counts[building] += 1
                plans[time].add(tuple(counts))

    return earnings[time_limit], sorted(plans[time_limit], reverse=True)


def main():
    parser = argparse.ArgumentParser(description="Find the most profitable building plans.")
    parser.add_argument("time_limit", type=int, help="available construction time")
    args = parser.parse_args()
    if args.time_limit < 0:
        parser.error("time limit must be non-negative")

    earnings, plans = max_profit(args.time_limit)
    print(f"Earnings: ${earnings}")
    print("Solutions")
    for number, (theatres, pubs, parks) in enumerate(plans, start=1):
        print(f"{number}. T: {theatres} P: {pubs} C: {parks}")


if __name__ == "__main__":
    main()
