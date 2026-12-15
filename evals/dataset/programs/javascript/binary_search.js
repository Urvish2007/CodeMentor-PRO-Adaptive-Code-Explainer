function binarySearch(arr, target) {
  let lo = 0;
  let hi = arr.length - 1;
  while (lo <= hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (arr[mid] === target) {
      return mid;
    }
    if (arr[mid] < target) {
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return -1;
}

const arr = [];
for (let v = 0; v < 3000000; v += 3) {
  arr.push(v);
}
const queries = [0, 3, 2999997, 1500000, 7, 2999998, 123456];
for (const q of queries) {
  console.log(q, binarySearch(arr, q));
}
