import "./globals.css";

export const metadata = {
  title: "PhD Pilot Next.js",
  description: "Membership and class management SPA target",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <div id="__next">{children}</div>
      </body>
    </html>
  );
}
