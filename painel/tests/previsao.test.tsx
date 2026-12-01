import { vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { ToastProvider } from "../src/lib/toast";
import { FiltrosProvider } from "../src/lib/filtros";
import { Projecao } from "../src/telas/Caixa/Projecao";
import { amostra, apiFalsa } from "./apiFalsa";

const montar = (ui: React.ReactElement) => render(<ToastProvider><FiltrosProvider>{ui}</FiltrosProvider></ToastProvider>);
beforeEach(() => { localStorage.clear(); window.matchMedia = ((q: string) => ({ matches: false, media: q, addEventListener: () => {}, removeEventListener: () => {} })) as unknown as typeof window.matchMedia; });
afterEach(() => { vi.unstubAllGlobals(); });

const env = (dados: object) => ({ ...amostra("contagens"), dados });

const projecao = () => env({
  saldo_inicial: "21499.47", aviso: "Entradas só do que você estimou a receber (valor, data e pagador) com data a vir; o que já venceu e não caiu no extrato não entra.",
  menor_saldo: { dia: "2026-10-09", saldo: "16218.92" },
  dias: [{ dia: "2026-10-09", entradas: "0.00", saidas: "5280.55", saldo: "16218.92" }, { dia: "2026-10-10", entradas: "0.00", saidas: "0.00", saldo: "16218.92" },
         { dia: "2026-10-25", entradas: "29715.25", saidas: "1500.00", saldo: "44434.17" }] });

test("Previsao mostra o saldo por dia (so os dias com movimento), sem fila de notas e sem chamar o Nibo", async () => {
  const chamadas = apiFalsa({ "caixa-projecao": projecao() });
  montar(<Projecao />);
  expect(await screen.findByText("Saldo hoje")).toBeInTheDocument();
  expect(screen.getByText("Menor saldo")).toBeInTheDocument();
  const tabela = screen.getByRole("table", { name: "Saldo projetado por dia" });
  expect(within(tabela).getAllByRole("row").length).toBe(1 + 2)   // cabeçalho + os 2 dias com movimento (10/10 não tem)
  expect(within(tabela).getByText("25/10")).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Fila de conferência com o extrato" })).toBeNull();
  expect(screen.getByText(/o que você estimou a receber/)).toBeInTheDocument();
  expect(chamadas.some((c) => /previsao|notas|nibo/.test(c.url))).toBe(false);
});
