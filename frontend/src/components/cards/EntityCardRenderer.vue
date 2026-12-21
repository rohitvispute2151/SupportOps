<script setup lang="ts">
import InvoiceCard from "@/components/cards/InvoiceCard.vue";
import OrderCard from "@/components/cards/OrderCard.vue";
import PaymentCard from "@/components/cards/PaymentCard.vue";
import SubscriptionCard from "@/components/cards/SubscriptionCard.vue";
import TicketCard from "@/components/cards/TicketCard.vue";
import type { CardPayload } from "@/types/chat";

defineProps<{ card: CardPayload }>();
</script>

<template>
  <OrderCard v-if="card.kind === 'order'" :card="card" />
  <InvoiceCard v-else-if="card.kind === 'invoice'" :card="card" />
  <SubscriptionCard v-else-if="card.kind === 'subscription'" :card="card" />
  <PaymentCard v-else-if="card.kind === 'payment'" :card="card" />
  <TicketCard v-else-if="card.kind === 'ticket'" :card="card" />
</template>
