export interface GiftCard {
  id: string;
  code: string;
  product_id: string;
  initial_balance: number;
  balance: number;
  currency: string;
  status: 'active' | 'redeemed' | 'expired' | 'blocked';
  expires_at: string | null;
}

// Тип операции (списание/пополнение) зависит от вашей схемы в Задаче 1 —
// опишите его здесь под формат своего API.
