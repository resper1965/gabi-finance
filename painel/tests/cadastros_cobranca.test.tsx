import { vi } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { ToastProvider } from "../src/lib/toast";
import { FiltrosProvider } from "../src/lib/filtros";
import { CadastrosCobranca } from "../src/telas/CadastrosCobranca";
import { amostra, apiFalsa } from "./apiFalsa";

const montar = (ui: React.ReactElement) => render(<ToastProvider><FiltrosProvider>{ui}</FiltrosProvider></ToastProvider>);
beforeEach(() => { localStorage.clear(); window.matchMedia = ((q: string) => ({ matches: false, media: q, addEventListener: () => {}, removeEventListener: () => {} })) as unknown as typeof window.matchMedia; });
afterEach(() => { vi.unstubAllGlobals(); });

const env = (nome: string, dados: object) => ({ ...amostra(nome), dados });
const empresas = () => env("cadastros-empresas", { itens: [{ id: "ness", nome: "Ness", cnpj: null, dados: { relacao: "contratante", obs: "x" }, origem: "manual", excluido_em: null }] });
const pessoas = () => env("cadastros-pessoas", { itens: [{ id: "ana", nome: "Ana", papel: null, telefone: null, dados: { canais: ["whatsapp:+5511911110000"], pode_pedir: false }, origem: "manual", excluido_em: null }] });

test("Cadastros da cobranca: salvar a empresa envia relacao e e-mail sem perder os outros dados", async () => {
  const chamadas = apiFalsa({ "cadastros-empresas": empresas(), "cadastros-pessoas": pessoas() });
  montar(<CadastrosCobranca />);
  const bloco = await screen.findByRole("region", { name: "Empresas" });
  fireEvent.change(within(bloco).getByLabelText("Relação de Ness"), { target: { value: "contratante" } });
  fireEvent.change(within(bloco).getByLabelText("E-mail de cobrança de Ness"), { target: { value: "fin@ness.com.br" } });
  fireEvent.click(within(bloco).getByRole("button", { name: "Salvar Ness" }));
  await waitFor(() => expect(chamadas.some((c) => c.metodo === "PATCH" && /cadastros\/empresas\/ness$/.test(c.url))).toBe(true));
  expect(chamadas.find((c) => c.metodo === "PATCH")!.corpo).toEqual({ dados: { relacao: "contratante", obs: "x", email_cobranca: "fin@ness.com.br" } });
});

test("Cadastros da cobranca: salvar os canais de uma pessoa", async () => {
  const chamadas = apiFalsa({ "cadastros-empresas": empresas(), "cadastros-pessoas": pessoas() });
  montar(<CadastrosCobranca />);
  const bloco = await screen.findByRole("region", { name: "Canais de cada pessoa" });
  fireEvent.change(within(bloco).getByLabelText("Canais de Ana"), { target: { value: "whatsapp:+5511911110000, telegram:@ana" } });
  fireEvent.click(within(bloco).getByRole("button", { name: "Salvar Ana" }));
  await waitFor(() => expect(chamadas.some((c) => c.metodo === "PATCH" && /cadastros\/pessoas\/ana$/.test(c.url))).toBe(true));
  expect((chamadas.find((c) => c.metodo === "PATCH")!.corpo as { dados: { canais: string[] } }).dados.canais).toEqual(["whatsapp:+5511911110000", "telegram:@ana"]);
});

test("Cadastros da cobranca: o Nibo foi descartado, nao ha blocos nem chamadas dele", async () => {
  const chamadas = apiFalsa({ "cadastros-empresas": empresas(), "cadastros-pessoas": pessoas() });
  montar(<CadastrosCobranca />);
  await screen.findByRole("region", { name: "Empresas" });
  expect(screen.queryByRole("region", { name: "Nibo" })).toBeNull();
  expect(screen.queryByRole("region", { name: "Categorias no Nibo" })).toBeNull();
  expect(chamadas.some((c) => /nibo|categorias/.test(c.url))).toBe(false);
});
