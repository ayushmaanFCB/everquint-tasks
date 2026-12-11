# Water Tank

Enter block heights to calculate how much water collects between them. The SVG chart shows the blocks and water depth at each position.

## Run

From the `water-tank` folder, open the page in your browser.

```powershell
Invoke-Item .\index.html
```

- Enter non-negative whole numbers separated by commas or spaces, then select **Calculate**.
- Select **Use example** to restore the assignment input.

## How it works

```mermaid
flowchart LR
    A[Read and validate heights] --> B[Place a pointer at each end]
    B --> C[Track each side's highest block]
    C --> D[Process the side with the lower maximum]
    D --> E[Record depth and advance the pointer]
    E --> F{Any columns left?}
    F -->|Yes| C
    F -->|No| G[Show total and draw the SVG]
```

- I use the **two-pointer algorithm**. The lower of the two running maxima sets the water level on the side being processed.
- The scan takes **O(n)** time. It stores one depth per position for the chart.

## Example

| Input heights | Water trapped |
| --- | ---: |
| `[0,4,0,0,0,6,0,6,4,0]` | 18 units |
| `[1,0,1]` | 1 unit |
| `[0,1,2,3]` | 0 units |
