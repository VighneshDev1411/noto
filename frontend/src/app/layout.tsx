export const metadata = {
  title: "Code Review Agent",
  description: "Autonomous AI Code Review Dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
