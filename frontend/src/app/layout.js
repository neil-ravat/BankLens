import "./globals.css";

export const metadata = {
  title: "BankLens — Transaction Narration Intelligence",
  description: "Explainable bank statement narration analytics and credit-risk intelligence.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col bg-[#f4f7f5] text-zinc-900">
        {children}
      </body>
    </html>
  );
}
