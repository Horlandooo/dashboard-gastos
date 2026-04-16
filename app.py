import streamlit as st
import pandas as pd
import plotly.express as px

def main():
    st.set_page_config(page_title="Control de Gastos", layout="wide")
    st.title("💰 Dashboard de Gastos por Investigador")

    uploaded_file = st.sidebar.file_uploader("Sube tu Excel", type=["xlsx"])

    if uploaded_file:
        try:
            df = pd.read_excel(uploaded_file)
            df = df.dropna(how='all')
            df.columns = df.columns.str.strip()

            # --- DETECTAR COLUMNAS ---
            col_fecha = [c for c in df.columns if 'fecha' in c.lower()][0]
            col_folio = [c for c in df.columns if 'folio' in c.lower()][0]
            col_persona = [c for c in df.columns if 'persona' in c.lower()][0]
            col_total = [c for c in df.columns if 'total' in c.lower()][0]
            col_rfc = [c for c in df.columns if 'rfc' in c.lower()][0]

            df[col_fecha] = pd.to_datetime(df[col_fecha], errors='coerce')

            # --- NIVEL FACTURA (QUITAR DUPLICADOS) ---
            df_facturas = df[[col_folio, col_fecha, col_persona, col_rfc, col_total]].drop_duplicates()

            # =========================
            # 🎛️ FILTROS SIDEBAR
            # =========================

            st.sidebar.header("Filtros")

            # --- FILTRO FECHA ---
            min_date = df_facturas[col_fecha].min()
            max_date = df_facturas[col_fecha].max()

            rango = st.sidebar.date_input("Rango de fechas", [min_date, max_date])

            if len(rango) == 2:
                df_facturas = df_facturas[
                    (df_facturas[col_fecha] >= pd.to_datetime(rango[0])) &
                    (df_facturas[col_fecha] <= pd.to_datetime(rango[1]))
                ]

            # --- FILTRO INVESTIGADORES ---
            st.sidebar.subheader("👤 Investigadores")

            investigadores = sorted(df_facturas[col_persona].dropna().unique())

            select_all_inv = st.sidebar.checkbox("Seleccionar todos (Investigadores)", value=True)

            if select_all_inv:
                seleccion_inv = investigadores
            else:
                seleccion_inv = st.sidebar.multiselect(
                    "Selecciona investigadores",
                    investigadores,
                    default=investigadores[:5] if len(investigadores) > 5 else investigadores
                )

            df_facturas = df_facturas[df_facturas[col_persona].isin(seleccion_inv)]

            # --- FILTRO PROVEEDORES (RFC) ---
            st.sidebar.subheader("🏢 Proveedores (RFC)")

            rfcs = sorted(df_facturas[col_rfc].dropna().unique())

            select_all_rfc = st.sidebar.checkbox("Seleccionar todos (RFC)", value=True)

            if select_all_rfc:
                seleccion_rfc = rfcs
            else:
                seleccion_rfc = st.sidebar.multiselect(
                    "Selecciona RFC",
                    rfcs,
                    default=rfcs[:5] if len(rfcs) > 5 else rfcs
                )

            df_facturas = df_facturas[df_facturas[col_rfc].isin(seleccion_rfc)]

            # --- VALIDACIÓN ---
            if df_facturas.empty:
                st.warning("No hay datos con los filtros seleccionados.")
                return

            # =========================
            # 📌 KPIs
            # =========================

            st.subheader("📌 Indicadores de Gasto")
            c1, c2, c3, c4 = st.columns(4)

            total_gasto = df_facturas[col_total].sum()
            num_facturas = df_facturas[col_folio].nunique()
            gasto_promedio = total_gasto / num_facturas if num_facturas else 0
            investigadores_unicos = df_facturas[col_persona].nunique()

            c1.metric("💰 Gasto Total", f"{total_gasto:,.2f}")
            c2.metric("🧾 Facturas", num_facturas)
            c3.metric("📊 Gasto Promedio", f"{gasto_promedio:,.2f}")
            c4.metric("👤 Investigadores", investigadores_unicos)

            # =========================
            # 👤 GASTO POR INVESTIGADOR
            # =========================

            st.subheader("👤 Gasto por Investigador")

            gasto_inv = df_facturas.groupby(col_persona)[col_total].sum().reset_index()

            fig1 = px.bar(
                gasto_inv.sort_values(col_total, ascending=False),
                x=col_persona,
                y=col_total,
                title="Gasto total por investigador"
            )

            st.plotly_chart(fig1, use_container_width=True)

            # --- TOP INVESTIGADORES ---
            top_n = st.slider("Top investigadores", 3, 20, 10)

            top_inv = gasto_inv.sort_values(col_total, ascending=False).head(top_n)

            fig2 = px.pie(
                top_inv,
                names=col_persona,
                values=col_total,
                title="Participación del gasto",
                hole=0.5
            )

            st.plotly_chart(fig2, use_container_width=True)

            # =========================
            # 🏢 GASTO POR PROVEEDOR
            # =========================

            st.subheader("🏢 Gasto por Proveedor (RFC)")

            gasto_rfc = df_facturas.groupby(col_rfc)[col_total].sum().reset_index()

            fig3 = px.bar(
                gasto_rfc.sort_values(col_total, ascending=False).head(10),
                x=col_rfc,
                y=col_total,
                title="Top proveedores por gasto"
            )

            st.plotly_chart(fig3, use_container_width=True)

            # =========================
            # 📈 TENDENCIA
            # =========================

            st.subheader("📈 Evolución del gasto")

            df_facturas['Mes'] = df_facturas[col_fecha].dt.to_period('M').astype(str)

            trend = df_facturas.groupby('Mes')[col_total].sum().reset_index()

            fig4 = px.line(
                trend,
                x='Mes',
                y=col_total,
                markers=True,
                title="Gasto mensual"
            )

            st.plotly_chart(fig4, use_container_width=True)

            # =========================
            # 🔍 TABLA FINAL
            # =========================

            with st.expander("Ver facturas filtradas"):
                st.dataframe(df_facturas, use_container_width=True)

        except Exception as e:
            st.error(f"Error: {e}")
    else:
        st.info("Sube un archivo para comenzar.")

if __name__ == "__main__":
    main()