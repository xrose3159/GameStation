/* Host-only decision clock. Uses the original worker's PauseCar message handler.
 * No positions, steering policy, track geometry or score is exposed by this API. */
({carId}) => {
    if (globalThis.__gamebenchDecisionClock) throw Error('Decision clock already installed');
    const original = globalThis.onmessage;
    if (typeof original !== 'function') throw Error('Original physics handler unavailable');
    let paused = true, activeCar = carId, timer = null, finish = null;
    const apply = value => original.call(globalThis, new MessageEvent('message', {
        data: {messageType: 7, carId: activeCar, isPaused: value}
    }));
    globalThis.onmessage = function(event) {
        const message = event.data;
        // The game's own UI must not unpause physics while the model is thinking.
        if (message.messageType === 7 && paused)
            return original.call(this, new MessageEvent('message', {
                data: {...message, isPaused: true}
            }));
        const result = original.call(this, event);
        if (message.messageType === 3 && message.carRecording == null) {
            activeCar = message.carId;
            apply(paused);
        }
        return result;
    };
    function stop() {
        paused = true;
        apply(true);
        if (timer !== null) clearTimeout(timer);
        timer = null;
        if (finish) { const resolve = finish; finish = null; resolve(); }
    }
    globalThis.__gamebenchDecisionClock = {
        pause: stop,
        async advance(ms) {
            if (!Number.isFinite(ms) || ms < 0 || ms > 5000) throw Error('advance_ms must be 0..5000');
            if (!paused || finish) throw Error('Another game interval is active');
            const started = performance.now();
            if (ms > 0) {
                paused = false;
                apply(false);
                await new Promise(resolve => {
                    finish = resolve;
                    timer = setTimeout(stop, ms);
                });
            }
            return {paused, requested_ms: ms, worker_started_ms: started,
                    worker_finished_ms: performance.now()};
        },
        status: () => ({paused})
    };
    apply(true);
    return {paused};
}
