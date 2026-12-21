import { nextTick, ref, type Ref } from "vue";

export function useAutoScroll(containerRef: Ref<HTMLElement | null>, thresholdPx = 96) {
  const isNearBottom = ref(true);
  const showJumpToLatest = ref(false);

  function handleScroll() {
    const el = containerRef.value;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    const near = distance <= thresholdPx;
    isNearBottom.value = near;
    showJumpToLatest.value = !near;
  }

  async function scrollToBottom(force = false) {
    await nextTick();
    const el = containerRef.value;
    if (!el) return;
    if (force || isNearBottom.value) {
      el.scrollTo({ top: el.scrollHeight, behavior: force ? "smooth" : "auto" });
      isNearBottom.value = true;
      showJumpToLatest.value = false;
    }
  }

  return {
    isNearBottom,
    showJumpToLatest,
    handleScroll,
    scrollToBottom,
  };
}
