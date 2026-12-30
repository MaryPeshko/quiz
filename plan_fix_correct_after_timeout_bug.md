I’d make the backend’s monotonic clock authoritative and use React’s timer only to display the countdown and request the timeout.

1. Start the server timer when the question is ready. For an image, React can notify the backend when the image has loaded; for audio, it already reports playback start. The backend records the start time and returns the limit. React starts its visual countdown from that confirmation. Since the browser and backend can’t observe the exact same playback instant, there may be a tiny local request delay; scoring should still use the backend’s clock.

2. Enforce the deadline on every answer submission. The backend checks elapsed time before checking whether the selected option is correct. If the deadline has passed, it records a no-answer result—no selected option, not correct, zero points—and advances the challenge. That way, a delayed browser timer or a late click can’t turn an expired answer into a correct one.

3. Make timeout and answer submission share one completion path. If React submits “no answer” at the limit, the backend records it. If an answer arrives after the limit first, the backend records the same timeout result and returns that outcome. Only one request can complete a question; duplicates must not create another answer or advance twice.

4. Test the boundary and races. Tests should cover a correct answer just within the limit, one just beyond it, a timeout request arriving too early, and answer and timeout requests arriving together. Late answers should no longer increase the “correct” count.

5. A separate backend timer thread isn’t necessary: the backend can compare the stored start time with its current monotonic time whenever an answer or timeout request arrives. This keeps the scoring rule server-authoritative while React remains responsible for showing the countdown.
