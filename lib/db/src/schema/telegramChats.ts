import { pgTable, serial, bigint, timestamp } from "drizzle-orm/pg-core";

export const telegramChatsTable = pgTable("telegram_chats", {
  id: serial("id").primaryKey(),
  chatId: bigint("chat_id", { mode: "number" }).notNull().unique(),
  registeredAt: timestamp("registered_at").notNull().defaultNow(),
});

export type TelegramChat = typeof telegramChatsTable.$inferSelect;
