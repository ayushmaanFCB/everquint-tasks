"use strict";

function parseHeights(input) {
  let values = input.trim();
  if (values.startsWith("[") && values.endsWith("]")) {
    values = values.slice(1, -1).trim();
    if (!values) return [];
  }
  if (!values) throw new Error("Enter block heights to calculate the water.");

  return values.split(values.includes(",") ? "," : /\s+/).map((value) => {
    const token = value.trim();
    const height = Number(token);
    if (!/^\d+$/.test(token) || !Number.isSafeInteger(height)) {
      throw new Error("Use whole numbers from 0 to 9,007,199,254,740,991.");
    }
    return height;
  });
}

function trapWater(heights) {
  const depths = new Array(heights.length).fill(0);
  let left = 0;
  let right = heights.length - 1;
  let leftMax = 0;
  let rightMax = 0;
  let total = 0n;

  while (left <= right) {
    if (leftMax <= rightMax) {
      leftMax = Math.max(leftMax, heights[left]);
      depths[left] = leftMax - heights[left];
      total += BigInt(depths[left]);
      left += 1;
    } else {
      rightMax = Math.max(rightMax, heights[right]);
      depths[right] = rightMax - heights[right];
      total += BigInt(depths[right]);
      right -= 1;
    }
  }
  return { total, depths };
}
