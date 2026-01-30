import NextAuth, { type DefaultSession } from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { type JWT } from "next-auth/jwt";

// 1. Augment the next-auth module
declare module "next-auth" {
  interface User {
    role?: string;
    accessToken?: string;
  }
  interface Session {
    accessToken?: string;
    user: {
      id: string;
      role?: string;
    } & DefaultSession["user"];
  }
}

// 2. Augment the next-auth/jwt module
declare module "next-auth/jwt" {
  interface JWT {
    role?: string;
    accessToken?: string;
  }
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt" },
  providers: [
    Credentials({
      name: "Credentials",
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials?.password) return null;

        try {
          const start = Date.now();
          const res = await fetch(`${process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000"}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              email: credentials.email,
              password: credentials.password,
            }),
          });

          const duration = Date.now() - start;
          console.log(`NEXTAUTH: /auth/login -> status=${res.status} (${duration}ms)`);

          let user = null;
          try {
            user = await res.json();
          } catch (e) {
            console.error("NEXTAUTH: failed to parse /auth/login response", e);
          }

          if (!res.ok) {
            console.error("NEXTAUTH: login failed response:", user);
            return null;
          }

          return {
            id: String(user.user_id),
            name: user.full_name || (user.email ? String(user.email).split("@")[0] : "User"),
            email: user.email,
            role: user.role,
            accessToken: user.access_token,
          };
        } catch (error) {
          console.error("Auth error:", error);
          return null;
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.sub = user.id;
        token.role = user.role;
        token.accessToken = user.accessToken;
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user) {
        session.user.id = token.sub as string;
        session.user.role = token.role as string;
        session.accessToken = token.accessToken as string;
      }
      return session;
    },
  },
  pages: {
    signIn: "/login",
    error: "/login",
  },
  secret: process.env.AUTH_SECRET || "default_secret_for_dev",
});
