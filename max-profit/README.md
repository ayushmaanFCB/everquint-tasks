# Max Profit

Choose a mix of buildings that maximizes earnings within a time limit. Only one building can be under construction at a time. Each completed building earns money for every remaining time unit.

## Run

From the `max-profit` folder, pass the time limit as a whole number.

```powershell
python main.py 7
```

```text
Earnings: $3000
Solutions
1. T: 1 P: 0 C: 0
2. T: 0 P: 1 C: 0
```

## How it works

```mermaid
flowchart LR
    A[Read the time limit] --> B[Solve smaller time limits first]
    B --> C[Try each building that fits]
    C --> D[Add its earnings to the best leftover result]
    D --> E[Keep the best total and any tied mixes]
    E --> F[Print earnings and building counts]
```

- I use **bottom-up dynamic programming (DP)** to solve every time limit from zero to the requested limit.
- For each possible first building, I multiply its rate by the time left after construction and add the best earnings for that remaining time.
- I store tied building counts in a set so each mix appears once, even if different build orders produce it.

## Building options

| Building | Build time | Earnings per operating unit |
| --- | ---: | ---: |
| Theatre (T) | 5 | $1,500 |
| Pub (P) | 4 | $1,000 |
| Commercial Park (C) | 10 | $2,000 |

## Sample results

| Time limit | Maximum earnings | Optimal mixes |
| ---: | ---: | --- |
| 7 | $3,000 | One theatre or one pub |
| 8 | $4,500 | One theatre |
| 13 | $16,500 | Two theatres |
