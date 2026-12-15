"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="error-page">
      <span className="eyebrow">YOUR ROBOTICS LAB</span>
      <h1>Let’s get you back to the lab.</h1>
      <p>Projects saved on this device are not affected.</p>
      <button className="button button-primary" onClick={reset}>
        Return to the lab
      </button>
    </main>
  );
}
