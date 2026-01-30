import "./globals.css";
import { AuthProvider } from "../context/auth-context";
import TopNav from "../components/TopNav";

export const metadata = {
  title: "ReportSaarthi",
  description: "FSR automation platform"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <AuthProvider>
          <div className="min-h-screen bg-gradient-to-br from-[#f7fbff] via-[#eef4ff] to-[#ffffff]">
            <TopNav />
            {children}
          </div>
        </AuthProvider>
      </body>
    </html>
  );
}