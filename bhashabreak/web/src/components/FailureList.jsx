import { useEffect, useState } from "react";
import Failure from "./Failure.jsx";

/** Shows a few replies at a time, so that the page stays quick. */
export default function FailureList({ rows, judge, empty = "No replies here." }) {
  const [count, setCount] = useState(4);
  useEffect(() => setCount(4), [rows]);
  if (!rows.length) return <p className="text-soft">{empty}</p>;
  return (
    <>
      {rows.slice(0, count).map((row) => <Failure key={row.id} row={row} judge={judge} />)}
      {count < rows.length && (
        <button onClick={() => setCount(count + 8)} className="mt-2 rounded-full border border-line px-4 py-2 text-sm font-medium hover:bg-slate-50">
          Show more ({rows.length - count} left)
        </button>
      )}
    </>
  );
}
