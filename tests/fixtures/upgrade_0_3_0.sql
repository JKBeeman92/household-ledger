--
-- PostgreSQL database dump
--


-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: api_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.api_tokens (
    id bigint NOT NULL,
    token_hash text NOT NULL,
    name text NOT NULL,
    scope text NOT NULL,
    owner_email text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    last_used_at timestamp with time zone,
    revoked_at timestamp with time zone,
    CONSTRAINT api_tokens_scope_check CHECK ((scope = ANY (ARRAY['read'::text, 'read+review'::text])))
);


--
-- Name: api_tokens_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.api_tokens_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: api_tokens_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.api_tokens_id_seq OWNED BY public.api_tokens.id;


--
-- Name: auth_sessions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.auth_sessions (
    id_hash text NOT NULL,
    sub text NOT NULL,
    email text DEFAULT ''::text NOT NULL,
    id_token text,
    access_token text,
    access_expires_at bigint,
    refresh_token text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    checked_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    groups text[]
);


--
-- Name: budget_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.budget_items (
    id bigint NOT NULL,
    source_file_id bigint NOT NULL,
    budget_month character(7) NOT NULL,
    grp text NOT NULL,
    item text NOT NULL,
    planned numeric(12,2) NOT NULL,
    spent numeric(12,2) NOT NULL,
    remaining numeric(12,2) NOT NULL
);


--
-- Name: budget_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.budget_items_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: budget_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.budget_items_id_seq OWNED BY public.budget_items.id;


--
-- Name: build_log; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.build_log (
    id bigint NOT NULL,
    started_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    ok boolean,
    summary text,
    detail text,
    findings jsonb
);


--
-- Name: build_log_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.build_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: build_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.build_log_id_seq OWNED BY public.build_log.id;


--
-- Name: cpi; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cpi (
    month character(7) NOT NULL,
    cpi numeric(9,3) NOT NULL,
    source text NOT NULL
);


--
-- Name: datasets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.datasets (
    name text NOT NULL,
    rows jsonb NOT NULL,
    built_at timestamp with time zone DEFAULT now() NOT NULL,
    row_count integer NOT NULL
);


--
-- Name: goals; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.goals (
    key text NOT NULL,
    value numeric(14,4),
    unit text DEFAULT ''::text NOT NULL,
    label text NOT NULL,
    note text DEFAULT ''::text NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    confirmed_at timestamp with time zone
);


--
-- Name: item_mapping; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.item_mapping (
    item text NOT NULL,
    canonical_item text NOT NULL,
    category text NOT NULL,
    flow text NOT NULL,
    note text DEFAULT ''::text NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT item_mapping_flow_check CHECK ((flow = ANY (ARRAY['income'::text, 'expense'::text, 'debt'::text, 'transfer'::text, 'plug'::text, 'zero'::text, 'exclude'::text, 'verify'::text])))
);


--
-- Name: ledger; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ledger (
    budget_month character(7) NOT NULL,
    calendar_month character(7) NOT NULL,
    date date NOT NULL,
    grp text NOT NULL,
    item text NOT NULL,
    type text NOT NULL,
    canonical_item text NOT NULL,
    category text NOT NULL,
    flow text NOT NULL,
    merchant text NOT NULL,
    merchant_norm text NOT NULL,
    amount numeric(12,2) NOT NULL,
    amount_real numeric(12,2) NOT NULL,
    earner text DEFAULT ''::text NOT NULL,
    payer text DEFAULT ''::text NOT NULL,
    employer text DEFAULT ''::text NOT NULL,
    is_transfer boolean NOT NULL,
    is_plug boolean NOT NULL,
    transfer_pair integer,
    in_totals boolean NOT NULL,
    has_note boolean NOT NULL,
    note text DEFAULT ''::text NOT NULL,
    source_file text NOT NULL,
    source_row integer NOT NULL
);


--
-- Name: life_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.life_events (
    month character(7) NOT NULL,
    label text NOT NULL
);


--
-- Name: review_jobs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.review_jobs (
    id bigint NOT NULL,
    month character(7) NOT NULL,
    state text NOT NULL,
    requested_by text,
    provider text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    started_at timestamp with time zone,
    finished_at timestamp with time zone,
    sections integer,
    error text,
    CONSTRAINT review_jobs_state_check CHECK ((state = ANY (ARRAY['queued'::text, 'running'::text, 'stored'::text, 'failed'::text])))
);


--
-- Name: review_jobs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.review_jobs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: review_jobs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.review_jobs_id_seq OWNED BY public.review_jobs.id;


--
-- Name: reviews; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviews (
    month character(7) NOT NULL,
    generated_at timestamp with time zone DEFAULT now() NOT NULL,
    model text NOT NULL,
    sections jsonb NOT NULL,
    prompt text NOT NULL,
    hand_edited_at timestamp with time zone
);


--
-- Name: schema_migrations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.schema_migrations (
    filename text NOT NULL,
    applied_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: settings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.settings (
    key text NOT NULL,
    value jsonb NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: source_file_history; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.source_file_history (
    id bigint NOT NULL,
    kind text NOT NULL,
    budget_month character(7) NOT NULL,
    filename text NOT NULL,
    sha256 text NOT NULL,
    row_count integer NOT NULL,
    uploaded_at timestamp with time zone NOT NULL,
    uploaded_by text,
    event text NOT NULL,
    event_at timestamp with time zone DEFAULT now() NOT NULL,
    event_by text,
    CONSTRAINT source_file_history_event_check CHECK ((event = ANY (ARRAY['replaced'::text, 'deleted'::text]))),
    CONSTRAINT source_file_history_kind_check CHECK ((kind = ANY (ARRAY['transactions'::text, 'budget_items'::text])))
);


--
-- Name: source_file_history_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.source_file_history_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: source_file_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.source_file_history_id_seq OWNED BY public.source_file_history.id;


--
-- Name: source_files; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.source_files (
    id bigint NOT NULL,
    kind text NOT NULL,
    budget_month character(7) NOT NULL,
    filename text NOT NULL,
    sha256 text NOT NULL,
    row_count integer NOT NULL,
    uploaded_at timestamp with time zone DEFAULT now() NOT NULL,
    uploaded_by text,
    profile_id bigint,
    content bytea,
    CONSTRAINT source_files_kind_check CHECK ((kind = ANY (ARRAY['transactions'::text, 'budget_items'::text]))),
    CONSTRAINT source_files_mapped_has_content CHECK (((profile_id IS NULL) OR (content IS NOT NULL)))
);


--
-- Name: source_files_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.source_files_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: source_files_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.source_files_id_seq OWNED BY public.source_files.id;


--
-- Name: source_profiles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.source_profiles (
    id bigint NOT NULL,
    name text NOT NULL,
    spec jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: source_profiles_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.source_profiles_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: source_profiles_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.source_profiles_id_seq OWNED BY public.source_profiles.id;


--
-- Name: transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.transactions (
    id bigint NOT NULL,
    source_file_id bigint NOT NULL,
    budget_month character(7) NOT NULL,
    row_no integer NOT NULL,
    grp text NOT NULL,
    item text NOT NULL,
    type text NOT NULL,
    date date NOT NULL,
    merchant text DEFAULT ''::text NOT NULL,
    account text DEFAULT ''::text NOT NULL,
    amount numeric(12,2) NOT NULL,
    note text DEFAULT ''::text NOT NULL
);


--
-- Name: transactions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.transactions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: transactions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.transactions_id_seq OWNED BY public.transactions.id;


--
-- Name: upload_batches; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.upload_batches (
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    uploaded_by text,
    results jsonb NOT NULL
);


--
-- Name: upload_batches_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.upload_batches_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: upload_batches_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.upload_batches_id_seq OWNED BY public.upload_batches.id;


--
-- Name: upload_pending; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.upload_pending (
    id bigint NOT NULL,
    batch text NOT NULL,
    filename text NOT NULL,
    data bytea NOT NULL,
    created_by text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: upload_pending_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.upload_pending_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: upload_pending_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.upload_pending_id_seq OWNED BY public.upload_pending.id;


--
-- Name: webhook_deliveries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.webhook_deliveries (
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    event text NOT NULL,
    month text,
    target text NOT NULL,
    ok boolean NOT NULL,
    http_status integer,
    error text,
    duration_ms integer DEFAULT 0 NOT NULL
);


--
-- Name: webhook_deliveries_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.webhook_deliveries_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: webhook_deliveries_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.webhook_deliveries_id_seq OWNED BY public.webhook_deliveries.id;


--
-- Name: webhook_months_notified; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.webhook_months_notified (
    month text NOT NULL,
    notified_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: api_tokens id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.api_tokens ALTER COLUMN id SET DEFAULT nextval('public.api_tokens_id_seq'::regclass);


--
-- Name: budget_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_items ALTER COLUMN id SET DEFAULT nextval('public.budget_items_id_seq'::regclass);


--
-- Name: build_log id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.build_log ALTER COLUMN id SET DEFAULT nextval('public.build_log_id_seq'::regclass);


--
-- Name: review_jobs id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_jobs ALTER COLUMN id SET DEFAULT nextval('public.review_jobs_id_seq'::regclass);


--
-- Name: source_file_history id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_file_history ALTER COLUMN id SET DEFAULT nextval('public.source_file_history_id_seq'::regclass);


--
-- Name: source_files id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_files ALTER COLUMN id SET DEFAULT nextval('public.source_files_id_seq'::regclass);


--
-- Name: source_profiles id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_profiles ALTER COLUMN id SET DEFAULT nextval('public.source_profiles_id_seq'::regclass);


--
-- Name: transactions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions ALTER COLUMN id SET DEFAULT nextval('public.transactions_id_seq'::regclass);


--
-- Name: upload_batches id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_batches ALTER COLUMN id SET DEFAULT nextval('public.upload_batches_id_seq'::regclass);


--
-- Name: upload_pending id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_pending ALTER COLUMN id SET DEFAULT nextval('public.upload_pending_id_seq'::regclass);


--
-- Name: webhook_deliveries id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.webhook_deliveries ALTER COLUMN id SET DEFAULT nextval('public.webhook_deliveries_id_seq'::regclass);


--
-- Data for Name: api_tokens; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.api_tokens (id, token_hash, name, scope, owner_email, created_at, last_used_at, revoked_at) FROM stdin;
\.


--
-- Data for Name: auth_sessions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.auth_sessions (id_hash, sub, email, id_token, access_token, access_expires_at, refresh_token, created_at, checked_at, expires_at, groups) FROM stdin;
\.


--
-- Data for Name: budget_items; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.budget_items (id, source_file_id, budget_month, grp, item, planned, spent, remaining) FROM stdin;
1	1	2025-01	Income	Rosie Paycheck	5640.00	5640.00	0.00
2	1	2025-01	Income	Sam Contract Income	1900.00	1836.48	63.52
3	1	2025-01	Giving	Charity	380.00	-380.00	0.00
4	1	2025-01	Savings	Emergency Fund	300.00	-300.00	0.00
5	1	2025-01	Savings	Holiday	100.00	0.00	100.00
6	1	2025-01	Housing	Rent	1450.00	-1450.00	0.00
7	1	2025-01	Utilities	Electric	95.00	-121.29	-26.29
8	1	2025-01	Utilities	Water	48.00	-47.48	0.52
9	1	2025-01	Utilities	Internet	65.00	-65.00	0.00
10	1	2025-01	Insurance	Renters Insurance	22.00	-22.00	0.00
11	1	2025-01	Insurance	Car Insurance	118.00	-118.00	0.00
12	1	2025-01	Food	Groceries	720.00	-807.66	-87.66
13	1	2025-01	Food	Eating Out	160.00	-190.82	-30.82
14	1	2025-01	Transportation	Fuel	140.00	-142.44	-2.44
15	1	2025-01	Transportation	Car Maintenance	60.00	0.00	60.00
16	1	2025-01	Health	Medicine	55.00	-78.03	-23.03
17	1	2025-01	Subscriptions	Streaming	32.00	-32.00	0.00
18	1	2025-01	Household	Household Supplies	85.00	-76.21	8.79
19	1	2025-01	Personal	Rosie Fun Money	120.00	-108.10	11.90
20	1	2025-01	Personal	Sam Fun Money	120.00	-115.19	4.81
21	1	2025-01	Fun	Date Night	100.00	-106.15	-6.15
22	1	2025-01	Debt	Student Loan	275.00	-275.00	0.00
23	1	2025-01	Other	Venmo Pass-Through	0.00	0.00	0.00
24	3	2026-01	Income	Rosie Paycheck	5880.00	5880.00	0.00
25	3	2026-01	Income	Sam Contract Income	1900.00	2144.27	-244.27
26	3	2026-01	Giving	Charity	380.00	-380.00	0.00
27	3	2026-01	Savings	Emergency Fund	300.00	-300.00	0.00
28	3	2026-01	Savings	Holiday	100.00	0.00	100.00
29	3	2026-01	Housing	Rent	1525.00	-1525.00	0.00
30	3	2026-01	Utilities	Electric	95.00	-117.71	-22.71
31	3	2026-01	Utilities	Water	48.00	-46.43	1.57
32	3	2026-01	Utilities	Internet	65.00	-65.00	0.00
33	3	2026-01	Insurance	Renters Insurance	22.00	-22.00	0.00
34	3	2026-01	Insurance	Car Insurance	118.00	-118.00	0.00
35	3	2026-01	Food	Groceries	720.00	-682.39	37.61
36	3	2026-01	Food	Eating Out	160.00	-156.75	3.25
37	3	2026-01	Transportation	Fuel	140.00	-160.65	-20.65
38	3	2026-01	Transportation	Car Maintenance	60.00	0.00	60.00
39	3	2026-01	Health	Medicine	55.00	-31.38	23.62
40	3	2026-01	Subscriptions	Streaming	32.00	-32.00	0.00
41	3	2026-01	Household	Household Supplies	85.00	-100.09	-15.09
42	3	2026-01	Personal	Rosie Fun Money	120.00	-141.87	-21.87
43	3	2026-01	Personal	Sam Fun Money	120.00	-121.96	-1.96
44	3	2026-01	Fun	Date Night	100.00	0.00	100.00
45	3	2026-01	Debt	Student Loan	275.00	-275.00	0.00
46	3	2026-01	Other	Venmo Pass-Through	0.00	0.00	0.00
47	5	2025-02	Income	Rosie Paycheck	3760.00	3760.00	0.00
48	5	2025-02	Income	Sam Contract Income	1900.00	2268.04	-368.04
49	5	2025-02	Giving	Charity	380.00	-380.00	0.00
50	5	2025-02	Savings	Emergency Fund	300.00	-300.00	0.00
51	5	2025-02	Savings	Holiday	100.00	0.00	100.00
52	5	2025-02	Housing	Rent	1450.00	-1450.00	0.00
53	5	2025-02	Utilities	Electric	95.00	-113.92	-18.92
54	5	2025-02	Utilities	Water	48.00	-48.11	-0.11
55	5	2025-02	Utilities	Internet	65.00	-65.00	0.00
56	5	2025-02	Insurance	Renters Insurance	22.00	-22.00	0.00
57	5	2025-02	Insurance	Car Insurance	118.00	-118.00	0.00
58	5	2025-02	Food	Groceries	720.00	-744.02	-24.02
59	5	2025-02	Food	Eating Out	160.00	-120.53	39.47
60	5	2025-02	Transportation	Fuel	140.00	-139.48	0.52
61	5	2025-02	Transportation	Car Maintenance	60.00	-158.77	-98.77
62	5	2025-02	Health	Medicine	55.00	-54.67	0.33
63	5	2025-02	Subscriptions	Streaming	32.00	-32.00	0.00
64	5	2025-02	Household	Household Supplies	85.00	-109.99	-24.99
65	5	2025-02	Personal	Rosie Fun Money	120.00	-100.80	19.20
66	5	2025-02	Personal	Sam Fun Money	120.00	-133.47	-13.47
67	5	2025-02	Fun	Date Night	100.00	0.00	100.00
68	5	2025-02	Debt	Student Loan	275.00	-275.00	0.00
69	5	2025-02	Other	Venmo Pass-Through	0.00	0.00	0.00
70	7	2026-02	Income	Rosie Paycheck	3920.00	3920.00	0.00
71	7	2026-02	Income	Sam Contract Income	1900.00	2329.60	-429.60
72	7	2026-02	Giving	Charity	380.00	-380.00	0.00
73	7	2026-02	Savings	Emergency Fund	300.00	-300.00	0.00
74	7	2026-02	Savings	Holiday	100.00	45.00	145.00
75	7	2026-02	Housing	Rent	1525.00	-1525.00	0.00
76	7	2026-02	Utilities	Electric	95.00	-113.72	-18.72
77	7	2026-02	Utilities	Water	48.00	-52.17	-4.17
78	7	2026-02	Utilities	Internet	65.00	-65.00	0.00
79	7	2026-02	Insurance	Renters Insurance	22.00	-22.00	0.00
80	7	2026-02	Insurance	Car Insurance	118.00	-118.00	0.00
81	7	2026-02	Food	Groceries	720.00	-799.51	-79.51
82	7	2026-02	Food	Eating Out	160.00	-159.02	0.98
83	7	2026-02	Transportation	Fuel	140.00	-116.48	23.52
84	7	2026-02	Transportation	Car Maintenance	60.00	-122.17	-62.17
85	7	2026-02	Health	Medicine	55.00	-50.56	4.44
86	7	2026-02	Subscriptions	Streaming	32.00	-32.00	0.00
87	7	2026-02	Household	Household Supplies	85.00	-101.57	-16.57
88	7	2026-02	Personal	Rosie Fun Money	120.00	-101.36	18.64
89	7	2026-02	Personal	Sam Fun Money	120.00	-112.90	7.10
90	7	2026-02	Fun	Date Night	100.00	-45.00	55.00
91	7	2026-02	Debt	Student Loan	275.00	-275.00	0.00
92	7	2026-02	Other	Venmo Pass-Through	0.00	0.00	0.00
93	9	2025-03	Income	Rosie Paycheck	3760.00	3760.00	0.00
94	9	2025-03	Income	Sam Contract Income	1900.00	1915.85	-15.85
95	9	2025-03	Giving	Charity	380.00	-380.00	0.00
96	9	2025-03	Savings	Emergency Fund	300.00	-300.00	0.00
97	9	2025-03	Savings	Holiday	100.00	0.00	100.00
98	9	2025-03	Housing	Rent	1450.00	-1450.00	0.00
99	9	2025-03	Utilities	Electric	95.00	-100.40	-5.40
100	9	2025-03	Utilities	Water	48.00	-43.14	4.86
101	9	2025-03	Utilities	Internet	65.00	-65.00	0.00
102	9	2025-03	Insurance	Renters Insurance	22.00	-22.00	0.00
103	9	2025-03	Insurance	Car Insurance	118.00	-118.00	0.00
104	9	2025-03	Food	Groceries	720.00	-811.43	-91.43
105	9	2025-03	Food	Eating Out	160.00	-136.22	23.78
106	9	2025-03	Transportation	Fuel	140.00	-163.88	-23.88
107	9	2025-03	Transportation	Car Maintenance	60.00	-136.64	-76.64
108	9	2025-03	Health	Medicine	55.00	-58.50	-3.50
109	9	2025-03	Subscriptions	Streaming	32.00	-32.00	0.00
110	9	2025-03	Household	Household Supplies	85.00	-103.64	-18.64
111	9	2025-03	Personal	Rosie Fun Money	120.00	-125.79	-5.79
112	9	2025-03	Personal	Sam Fun Money	120.00	-130.54	-10.54
113	9	2025-03	Fun	Date Night	100.00	0.00	100.00
114	9	2025-03	Debt	Student Loan	275.00	-275.00	0.00
115	9	2025-03	Other	Venmo Pass-Through	0.00	0.00	0.00
116	11	2026-03	Income	Rosie Paycheck	3920.00	3920.00	0.00
117	11	2026-03	Income	Sam Contract Income	1900.00	2120.15	-220.15
118	11	2026-03	Giving	Charity	380.00	-380.00	0.00
119	11	2026-03	Savings	Emergency Fund	300.00	-300.00	0.00
120	11	2026-03	Savings	Holiday	100.00	0.00	100.00
121	11	2026-03	Housing	Rent	1525.00	-1525.00	0.00
122	11	2026-03	Utilities	Electric	95.00	-89.02	5.98
123	11	2026-03	Utilities	Water	48.00	-47.00	1.00
124	11	2026-03	Utilities	Internet	65.00	-65.00	0.00
125	11	2026-03	Insurance	Renters Insurance	22.00	-22.00	0.00
126	11	2026-03	Insurance	Car Insurance	118.00	-118.00	0.00
127	11	2026-03	Food	Groceries	720.00	-771.70	-51.70
128	11	2026-03	Food	Eating Out	160.00	-214.77	-54.77
129	11	2026-03	Transportation	Fuel	140.00	-115.33	24.67
130	11	2026-03	Transportation	Car Maintenance	60.00	-159.52	-99.52
131	11	2026-03	Health	Medicine	55.00	-49.60	5.40
132	11	2026-03	Subscriptions	Streaming	32.00	-32.00	0.00
133	11	2026-03	Household	Household Supplies	85.00	-83.62	1.38
134	11	2026-03	Personal	Rosie Fun Money	120.00	-93.09	26.91
135	11	2026-03	Personal	Sam Fun Money	120.00	-105.36	14.64
136	11	2026-03	Fun	Date Night	100.00	-116.19	-16.19
137	11	2026-03	Debt	Student Loan	275.00	-275.00	0.00
138	11	2026-03	Other	Venmo Pass-Through	0.00	0.00	0.00
139	13	2025-04	Income	Rosie Paycheck	3760.00	3760.00	0.00
140	13	2025-04	Income	Sam Contract Income	1900.00	2072.61	-172.61
141	13	2025-04	Giving	Charity	380.00	-380.00	0.00
142	13	2025-04	Savings	Emergency Fund	300.00	-300.00	0.00
143	13	2025-04	Savings	Holiday	100.00	0.00	100.00
144	13	2025-04	Housing	Rent	1450.00	-1450.00	0.00
145	13	2025-04	Utilities	Electric	95.00	-92.71	2.29
146	13	2025-04	Utilities	Water	48.00	-50.56	-2.56
147	13	2025-04	Utilities	Internet	65.00	-65.00	0.00
148	13	2025-04	Insurance	Renters Insurance	22.00	-22.00	0.00
149	13	2025-04	Insurance	Car Insurance	118.00	-118.00	0.00
150	13	2025-04	Food	Groceries	720.00	-641.94	78.06
151	13	2025-04	Food	Eating Out	160.00	-140.25	19.75
152	13	2025-04	Transportation	Fuel	140.00	-112.27	27.73
153	13	2025-04	Transportation	Car Maintenance	60.00	-169.96	-109.96
154	13	2025-04	Health	Medicine	55.00	-50.18	4.82
155	13	2025-04	Subscriptions	Streaming	32.00	-32.00	0.00
156	13	2025-04	Household	Household Supplies	85.00	-93.03	-8.03
157	13	2025-04	Personal	Rosie Fun Money	120.00	-133.39	-13.39
158	13	2025-04	Personal	Sam Fun Money	120.00	-125.89	-5.89
159	13	2025-04	Fun	Date Night	100.00	0.00	100.00
160	13	2025-04	Debt	Student Loan	275.00	-275.00	0.00
161	13	2025-04	Other	Venmo Pass-Through	0.00	0.00	0.00
162	15	2026-04	Income	Rosie Paycheck	3920.00	3920.00	0.00
163	15	2026-04	Income	Sam Contract Income	1900.00	2214.06	-314.06
164	15	2026-04	Giving	Charity	380.00	-380.00	0.00
165	15	2026-04	Savings	Emergency Fund	300.00	-300.00	0.00
166	15	2026-04	Savings	Holiday	100.00	0.00	100.00
167	15	2026-04	Housing	Rent	1525.00	-1525.00	0.00
168	15	2026-04	Utilities	Electric	95.00	-100.41	-5.41
169	15	2026-04	Utilities	Water	48.00	-47.29	0.71
170	15	2026-04	Utilities	Internet	65.00	-65.00	0.00
171	15	2026-04	Insurance	Renters Insurance	22.00	-22.00	0.00
172	15	2026-04	Insurance	Car Insurance	118.00	-118.00	0.00
173	15	2026-04	Food	Groceries	720.00	-743.23	-23.23
174	15	2026-04	Food	Eating Out	160.00	-125.73	34.27
175	15	2026-04	Transportation	Fuel	140.00	-122.89	17.11
176	15	2026-04	Transportation	Car Maintenance	60.00	-117.68	-57.68
177	15	2026-04	Health	Medicine	55.00	-47.28	7.72
178	15	2026-04	Subscriptions	Streaming	32.00	-32.00	0.00
179	15	2026-04	Household	Household Supplies	85.00	-105.62	-20.62
180	15	2026-04	Personal	Rosie Fun Money	120.00	-116.23	3.77
181	15	2026-04	Personal	Sam Fun Money	120.00	-96.30	23.70
182	15	2026-04	Fun	Date Night	100.00	-90.56	9.44
183	15	2026-04	Debt	Student Loan	275.00	-275.00	0.00
184	15	2026-04	Other	Venmo Pass-Through	0.00	0.00	0.00
185	17	2025-05	Income	Rosie Paycheck	3760.00	3760.00	0.00
186	17	2025-05	Income	Sam Contract Income	1900.00	1661.12	238.88
187	17	2025-05	Giving	Charity	380.00	-380.00	0.00
188	17	2025-05	Savings	Emergency Fund	300.00	-300.00	0.00
189	17	2025-05	Savings	Holiday	100.00	40.00	140.00
190	17	2025-05	Housing	Rent	1450.00	-1450.00	0.00
191	17	2025-05	Utilities	Electric	95.00	-111.51	-16.51
192	17	2025-05	Utilities	Water	48.00	-44.86	3.14
193	17	2025-05	Utilities	Internet	65.00	-65.00	0.00
194	17	2025-05	Insurance	Renters Insurance	22.00	-22.00	0.00
195	17	2025-05	Insurance	Car Insurance	118.00	-118.00	0.00
196	17	2025-05	Food	Groceries	720.00	-764.74	-44.74
197	17	2025-05	Food	Eating Out	160.00	-165.59	-5.59
198	17	2025-05	Transportation	Fuel	140.00	-148.57	-8.57
199	17	2025-05	Transportation	Car Maintenance	60.00	-126.38	-66.38
200	17	2025-05	Health	Medicine	55.00	-56.86	-1.86
201	17	2025-05	Subscriptions	Streaming	32.00	-32.00	0.00
202	17	2025-05	Household	Household Supplies	85.00	-62.08	22.92
203	17	2025-05	Personal	Rosie Fun Money	120.00	-95.62	24.38
204	17	2025-05	Personal	Sam Fun Money	120.00	-130.03	-10.03
205	17	2025-05	Fun	Date Night	100.00	-140.74	-40.74
206	17	2025-05	Debt	Student Loan	275.00	-275.00	0.00
207	17	2025-05	Other	Venmo Pass-Through	0.00	0.00	0.00
208	19	2026-05	Income	Rosie Paycheck	3920.00	3920.00	0.00
209	19	2026-05	Income	Sam Contract Income	1900.00	2089.34	-189.34
210	19	2026-05	Giving	Charity	380.00	-380.00	0.00
211	19	2026-05	Savings	Emergency Fund	300.00	-300.00	0.00
212	19	2026-05	Savings	Holiday	100.00	50.00	150.00
213	19	2026-05	Housing	Rent	1525.00	-1525.00	0.00
214	19	2026-05	Utilities	Electric	95.00	-91.93	3.07
215	19	2026-05	Utilities	Water	48.00	-44.30	3.70
216	19	2026-05	Utilities	Internet	65.00	-65.00	0.00
217	19	2026-05	Insurance	Renters Insurance	22.00	-22.00	0.00
218	19	2026-05	Insurance	Car Insurance	118.00	-118.00	0.00
219	19	2026-05	Food	Groceries	720.00	-713.37	6.63
220	19	2026-05	Food	Eating Out	160.00	-207.48	-47.48
221	19	2026-05	Transportation	Fuel	140.00	-141.35	-1.35
222	19	2026-05	Transportation	Car Maintenance	60.00	-67.34	-7.34
223	19	2026-05	Health	Medicine	55.00	-70.69	-15.69
224	19	2026-05	Subscriptions	Streaming	32.00	-32.00	0.00
225	19	2026-05	Household	Household Supplies	85.00	-94.09	-9.09
226	19	2026-05	Personal	Rosie Fun Money	120.00	-126.50	-6.50
227	19	2026-05	Personal	Sam Fun Money	120.00	-109.30	10.70
228	19	2026-05	Fun	Date Night	100.00	-132.12	-32.12
229	19	2026-05	Debt	Student Loan	275.00	-275.00	0.00
230	19	2026-05	Other	Venmo Pass-Through	0.00	0.00	0.00
231	21	2025-06	Income	Rosie Paycheck	3760.00	3760.00	0.00
232	21	2025-06	Income	Sam Contract Income	1900.00	1882.57	17.43
233	21	2025-06	Giving	Charity	380.00	-380.00	0.00
234	21	2025-06	Savings	Emergency Fund	300.00	-300.00	0.00
235	21	2025-06	Savings	Holiday	100.00	0.00	100.00
236	21	2025-06	Housing	Rent	1450.00	-1450.00	0.00
237	21	2025-06	Utilities	Electric	95.00	-88.25	6.75
238	21	2025-06	Utilities	Water	48.00	-52.00	-4.00
239	21	2025-06	Utilities	Internet	65.00	-65.00	0.00
240	21	2025-06	Insurance	Renters Insurance	22.00	-22.00	0.00
241	21	2025-06	Insurance	Car Insurance	118.00	-118.00	0.00
242	21	2025-06	Food	Groceries	720.00	-635.19	84.81
243	21	2025-06	Food	Eating Out	160.00	-184.54	-24.54
244	21	2025-06	Transportation	Fuel	140.00	-112.92	27.08
245	21	2025-06	Transportation	Car Maintenance	60.00	0.00	60.00
246	21	2025-06	Health	Medicine	55.00	-32.53	22.47
247	21	2025-06	Subscriptions	Streaming	32.00	-32.00	0.00
248	21	2025-06	Household	Household Supplies	85.00	-107.45	-22.45
249	21	2025-06	Personal	Rosie Fun Money	120.00	-135.41	-15.41
250	21	2025-06	Personal	Sam Fun Money	120.00	-93.88	26.12
251	21	2025-06	Fun	Date Night	100.00	-69.69	30.31
252	21	2025-06	Debt	Student Loan	275.00	-275.00	0.00
253	21	2025-06	Other	Venmo Pass-Through	0.00	0.00	0.00
254	23	2026-06	Income	Rosie Paycheck	3920.00	3920.00	0.00
255	23	2026-06	Income	Sam Contract Income	1900.00	2240.41	-340.41
256	23	2026-06	Giving	Charity	380.00	-380.00	0.00
257	23	2026-06	Savings	Emergency Fund	300.00	-300.00	0.00
258	23	2026-06	Savings	Holiday	100.00	0.00	100.00
259	23	2026-06	Housing	Rent	1525.00	-1525.00	0.00
260	23	2026-06	Utilities	Electric	95.00	-86.36	8.64
261	23	2026-06	Utilities	Water	48.00	-51.06	-3.06
262	23	2026-06	Utilities	Internet	65.00	-65.00	0.00
263	23	2026-06	Insurance	Renters Insurance	22.00	-22.00	0.00
264	23	2026-06	Insurance	Car Insurance	118.00	-118.00	0.00
265	23	2026-06	Food	Groceries	720.00	-726.94	-6.94
266	23	2026-06	Food	Eating Out	160.00	-187.13	-27.13
267	23	2026-06	Transportation	Fuel	140.00	-150.82	-10.82
268	23	2026-06	Transportation	Car Maintenance	60.00	0.00	60.00
269	23	2026-06	Health	Medicine	55.00	-43.09	11.91
270	23	2026-06	Subscriptions	Streaming	32.00	-32.00	0.00
271	23	2026-06	Household	Household Supplies	85.00	-59.92	25.08
272	23	2026-06	Personal	Rosie Fun Money	120.00	-118.29	1.71
273	23	2026-06	Personal	Sam Fun Money	120.00	-91.26	28.74
274	23	2026-06	Fun	Date Night	100.00	-97.98	2.02
275	23	2026-06	Debt	Student Loan	275.00	-275.00	0.00
276	23	2026-06	Other	Venmo Pass-Through	0.00	0.00	0.00
277	25	2025-07	Income	Rosie Paycheck	3920.00	3920.00	0.00
278	25	2025-07	Income	Sam Contract Income	1900.00	2129.87	-229.87
279	25	2025-07	Giving	Charity	380.00	-380.00	0.00
280	25	2025-07	Savings	Emergency Fund	300.00	-300.00	0.00
281	25	2025-07	Savings	Holiday	100.00	0.00	100.00
282	25	2025-07	Housing	Rent	1450.00	-1450.00	0.00
283	25	2025-07	Utilities	Electric	95.00	-130.80	-35.80
284	25	2025-07	Utilities	Water	48.00	-49.16	-1.16
285	25	2025-07	Utilities	Internet	65.00	-65.00	0.00
286	25	2025-07	Insurance	Renters Insurance	22.00	-22.00	0.00
287	25	2025-07	Insurance	Car Insurance	118.00	-118.00	0.00
288	25	2025-07	Food	Groceries	720.00	-767.66	-47.66
289	25	2025-07	Food	Eating Out	160.00	-139.70	20.30
290	25	2025-07	Transportation	Fuel	140.00	-146.73	-6.73
291	25	2025-07	Transportation	Car Maintenance	60.00	0.00	60.00
292	25	2025-07	Health	Medicine	55.00	-34.33	20.67
293	25	2025-07	Subscriptions	Streaming	32.00	-32.00	0.00
294	25	2025-07	Household	Household Supplies	85.00	-95.67	-10.67
295	25	2025-07	Personal	Rosie Fun Money	120.00	-126.82	-6.82
296	25	2025-07	Personal	Sam Fun Money	120.00	-93.51	26.49
297	25	2025-07	Fun	Date Night	100.00	-92.38	7.62
298	25	2025-07	Debt	Student Loan	275.00	-275.00	0.00
299	25	2025-07	Other	Venmo Pass-Through	0.00	0.00	0.00
300	27	2025-08	Income	Rosie Paycheck	5880.00	5880.00	0.00
301	27	2025-08	Income	Sam Contract Income	1900.00	1972.07	-72.07
302	27	2025-08	Giving	Charity	380.00	-380.00	0.00
303	27	2025-08	Savings	Emergency Fund	300.00	-300.00	0.00
304	27	2025-08	Savings	Holiday	100.00	0.00	100.00
305	27	2025-08	Housing	Rent	1450.00	-1450.00	0.00
306	27	2025-08	Utilities	Electric	95.00	-129.63	-34.63
307	27	2025-08	Utilities	Water	48.00	-48.36	-0.36
308	27	2025-08	Utilities	Internet	65.00	-65.00	0.00
309	27	2025-08	Insurance	Renters Insurance	22.00	-22.00	0.00
310	27	2025-08	Insurance	Car Insurance	118.00	-118.00	0.00
311	27	2025-08	Food	Groceries	720.00	-622.14	97.86
312	27	2025-08	Food	Eating Out	160.00	-204.43	-44.43
313	27	2025-08	Transportation	Fuel	140.00	-116.09	23.91
314	27	2025-08	Transportation	Car Maintenance	60.00	0.00	60.00
315	27	2025-08	Health	Medicine	55.00	-56.57	-1.57
316	27	2025-08	Subscriptions	Streaming	32.00	-32.00	0.00
317	27	2025-08	Household	Household Supplies	85.00	-67.79	17.21
318	27	2025-08	Personal	Rosie Fun Money	120.00	-130.03	-10.03
319	27	2025-08	Personal	Sam Fun Money	120.00	-118.17	1.83
320	27	2025-08	Fun	Date Night	100.00	-121.22	-21.22
321	27	2025-08	Debt	Student Loan	275.00	-275.00	0.00
322	27	2025-08	Other	Venmo Pass-Through	0.00	0.00	0.00
323	29	2025-09	Income	Rosie Paycheck	3920.00	3920.00	0.00
324	29	2025-09	Income	Sam Contract Income	1900.00	2187.58	-287.58
325	29	2025-09	Giving	Charity	380.00	-380.00	0.00
326	29	2025-09	Savings	Emergency Fund	300.00	-300.00	0.00
327	29	2025-09	Savings	Holiday	100.00	0.00	100.00
328	29	2025-09	Housing	Rent	1450.00	-1450.00	0.00
329	29	2025-09	Utilities	Electric	95.00	-97.73	-2.73
330	29	2025-09	Utilities	Water	48.00	-44.60	3.40
331	29	2025-09	Utilities	Internet	65.00	-65.00	0.00
332	29	2025-09	Insurance	Renters Insurance	22.00	-22.00	0.00
333	29	2025-09	Insurance	Car Insurance	118.00	-118.00	0.00
334	29	2025-09	Food	Groceries	720.00	-679.05	40.95
335	29	2025-09	Food	Eating Out	160.00	-175.88	-15.88
336	29	2025-09	Transportation	Fuel	140.00	-118.34	21.66
337	29	2025-09	Transportation	Car Maintenance	60.00	-108.03	-48.03
338	29	2025-09	Health	Medicine	55.00	-28.29	26.71
339	29	2025-09	Subscriptions	Streaming	32.00	-32.00	0.00
340	29	2025-09	Household	Household Supplies	85.00	-68.27	16.73
341	29	2025-09	Personal	Rosie Fun Money	120.00	-88.66	31.34
342	29	2025-09	Personal	Sam Fun Money	120.00	-86.05	33.95
343	29	2025-09	Fun	Date Night	100.00	0.00	100.00
344	29	2025-09	Debt	Student Loan	275.00	-275.00	0.00
345	29	2025-09	Other	Venmo Pass-Through	0.00	0.00	0.00
346	31	2025-10	Income	Rosie Paycheck	3920.00	3920.00	0.00
347	31	2025-10	Income	Sam Contract Income	1900.00	2021.62	-121.62
348	31	2025-10	Giving	Charity	380.00	-380.00	0.00
349	31	2025-10	Savings	Emergency Fund	300.00	-300.00	0.00
350	31	2025-10	Savings	Holiday	100.00	0.00	100.00
351	31	2025-10	Housing	Rent	1525.00	-1525.00	0.00
352	31	2025-10	Utilities	Electric	95.00	-102.71	-7.71
353	31	2025-10	Utilities	Water	48.00	-45.87	2.13
354	31	2025-10	Utilities	Internet	65.00	-65.00	0.00
355	31	2025-10	Insurance	Renters Insurance	22.00	-22.00	0.00
356	31	2025-10	Insurance	Car Insurance	118.00	-118.00	0.00
357	31	2025-10	Food	Groceries	720.00	-783.85	-63.85
358	31	2025-10	Food	Eating Out	160.00	-194.17	-34.17
359	31	2025-10	Transportation	Fuel	140.00	-137.46	2.54
360	31	2025-10	Transportation	Car Maintenance	60.00	-67.22	-7.22
361	31	2025-10	Health	Medicine	55.00	-39.77	15.23
362	31	2025-10	Subscriptions	Streaming	32.00	-32.00	0.00
363	31	2025-10	Household	Household Supplies	85.00	-81.13	3.87
364	31	2025-10	Personal	Rosie Fun Money	120.00	-113.91	6.09
365	31	2025-10	Personal	Sam Fun Money	120.00	-93.39	26.61
366	31	2025-10	Fun	Date Night	100.00	-77.56	22.44
367	31	2025-10	Debt	Student Loan	275.00	-275.00	0.00
368	31	2025-10	Other	Venmo Pass-Through	0.00	0.00	0.00
369	33	2025-11	Income	Rosie Paycheck	3920.00	3920.00	0.00
370	33	2025-11	Income	Sam Contract Income	1900.00	1782.94	117.06
371	33	2025-11	Giving	Charity	380.00	-380.00	0.00
372	33	2025-11	Savings	Emergency Fund	300.00	-300.00	0.00
373	33	2025-11	Savings	Holiday	100.00	60.00	160.00
374	33	2025-11	Housing	Rent	1525.00	-1525.00	0.00
375	33	2025-11	Utilities	Electric	95.00	-89.96	5.04
376	33	2025-11	Utilities	Water	48.00	-49.87	-1.87
377	33	2025-11	Utilities	Internet	65.00	-65.00	0.00
378	33	2025-11	Insurance	Renters Insurance	22.00	-22.00	0.00
379	33	2025-11	Insurance	Car Insurance	118.00	-118.00	0.00
380	33	2025-11	Food	Groceries	720.00	-714.07	5.93
381	33	2025-11	Food	Eating Out	160.00	-174.24	-14.24
382	33	2025-11	Transportation	Fuel	140.00	-150.39	-10.39
383	33	2025-11	Transportation	Car Maintenance	60.00	0.00	60.00
384	33	2025-11	Health	Medicine	55.00	-74.43	-19.43
385	33	2025-11	Subscriptions	Streaming	32.00	-32.00	0.00
386	33	2025-11	Household	Household Supplies	85.00	-103.03	-18.03
387	33	2025-11	Personal	Rosie Fun Money	120.00	-117.73	2.27
388	33	2025-11	Personal	Sam Fun Money	120.00	-90.71	29.29
389	33	2025-11	Fun	Date Night	100.00	-133.64	-33.64
390	33	2025-11	Debt	Student Loan	275.00	-275.00	0.00
391	33	2025-11	Other	Venmo Pass-Through	0.00	0.00	0.00
392	35	2025-12	Income	Rosie Paycheck	3920.00	3920.00	0.00
393	35	2025-12	Income	Sam Contract Income	1900.00	1644.92	255.08
394	35	2025-12	Giving	Charity	580.00	-580.00	0.00
395	35	2025-12	Savings	Emergency Fund	300.00	-300.00	0.00
396	35	2025-12	Savings	Holiday	380.00	-380.00	0.00
397	35	2025-12	Housing	Rent	1525.00	-1525.00	0.00
398	35	2025-12	Utilities	Electric	95.00	-124.34	-29.34
399	35	2025-12	Utilities	Water	48.00	-43.27	4.73
400	35	2025-12	Utilities	Internet	65.00	-65.00	0.00
401	35	2025-12	Insurance	Renters Insurance	22.00	-22.00	0.00
402	35	2025-12	Insurance	Car Insurance	118.00	-118.00	0.00
403	35	2025-12	Food	Groceries	720.00	-723.46	-3.46
404	35	2025-12	Food	Eating Out	160.00	-118.37	41.63
405	35	2025-12	Transportation	Fuel	140.00	-156.27	-16.27
406	35	2025-12	Transportation	Car Maintenance	60.00	-157.18	-97.18
407	35	2025-12	Health	Medicine	55.00	-47.33	7.67
408	35	2025-12	Subscriptions	Streaming	32.00	-32.00	0.00
409	35	2025-12	Household	Household Supplies	85.00	-64.76	20.24
410	35	2025-12	Personal	Rosie Fun Money	120.00	-143.81	-23.81
411	35	2025-12	Personal	Sam Fun Money	120.00	-84.33	35.67
412	35	2025-12	Fun	Date Night	100.00	-95.98	4.02
413	35	2025-12	Debt	Student Loan	275.00	-275.00	0.00
414	35	2025-12	Other	Venmo Pass-Through	0.00	0.00	0.00
\.


--
-- Data for Name: build_log; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.build_log (id, started_at, finished_at, ok, summary, detail, findings) FROM stdin;
1	2026-12-01 21:40:55.471517+00	2026-12-01 21:40:55.733546+00	t	816 ledger rows; all 414 envelope-months reconcile	$ build_ledger.py\nrows in: 834  excluded: {'Venmo Pass-Through': 18}  rows out: 816\ntransfers: 0  paired: 0  plugs: 0\nin totals: 816  CPI base 2026-10=336.298\nflows: {'expense': 725, 'income': 73, 'debt': 18}\n\n$ aggregate.py\n[\n{\n"y": "2025",\n"months": 12,\n"income": 73295.67,\n"spend": 49385.63,\n"debt": 3300.0,\n"net": 20610.04,\n"savings_rate": 0.2812\n},\n{\n"y": "2026",\n"months": 6,\n"income": 38617.83,\n"spend": 24860.43,\n"debt": 1650.0,\n"net": 12107.4,\n"savings_rate": 0.3135\n}\n]\ndebts: [('Student Loan', '2025-01', '2026-06', 4950.0)]\nexclusions: {'transfers_tagged': 0, 'transfers_paired': 0, 'plugs': 0, 'income_typed_transfers_total': 0, 'family_loan_in': 0, 'family_loan_out': 0, 'offbudget_outflows_unpaired': 0, 'excluded_items': {'Venmo Pass-Through': 18}, 'excluded_amounts': {'Venmo Pass-Through': 567.7}}\njson bytes: 16794\n\n$ make_datasets.py\nmonthly             18 rows\nyearly               2 rows\ncat_year            26 rows\ncat_month          229 rows\nitem_year           40 rows\npeople              10 rows\nemployer            18 rows\ndebts                1 rows\nrecurring            6 rows\nevents               4 rows\nbuild_meta           1 rows\ncpi                107 rows\nexclusions          11 rows\nverify               0 rows\nslush                6 rows\ngoal_config          1 rows\nreconciliation       0 rows\n\n$ make_budget_items.py\n396 rows\n	{"unmapped": [], "reconciliation": {"clean": true, "counts": {"OK": 380, "OK_NO_ACTIVITY": 34}, "problems": []}}
\.


--
-- Data for Name: cpi; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.cpi (month, cpi, source) FROM stdin;
2017-12	247.805	FRED CPIAUCSL
2018-01	248.859	FRED CPIAUCSL
2018-02	249.529	FRED CPIAUCSL
2018-03	249.577	FRED CPIAUCSL
2018-04	250.227	FRED CPIAUCSL
2018-05	250.792	FRED CPIAUCSL
2018-06	251.018	FRED CPIAUCSL
2018-07	251.214	FRED CPIAUCSL
2018-08	251.663	FRED CPIAUCSL
2018-09	252.182	FRED CPIAUCSL
2018-10	252.772	FRED CPIAUCSL
2018-11	252.594	FRED CPIAUCSL
2018-12	252.767	FRED CPIAUCSL
2019-01	252.561	FRED CPIAUCSL
2019-02	253.319	FRED CPIAUCSL
2019-03	254.277	FRED CPIAUCSL
2019-04	255.233	FRED CPIAUCSL
2019-05	255.296	FRED CPIAUCSL
2019-06	255.213	FRED CPIAUCSL
2019-07	255.802	FRED CPIAUCSL
2019-08	256.036	FRED CPIAUCSL
2019-09	256.430	FRED CPIAUCSL
2019-10	257.155	FRED CPIAUCSL
2019-11	257.879	FRED CPIAUCSL
2019-12	258.630	FRED CPIAUCSL
2020-01	259.127	FRED CPIAUCSL
2020-02	259.250	FRED CPIAUCSL
2020-03	258.076	FRED CPIAUCSL
2020-04	256.032	FRED CPIAUCSL
2020-05	255.802	FRED CPIAUCSL
2020-06	257.042	FRED CPIAUCSL
2020-07	258.352	FRED CPIAUCSL
2020-08	259.316	FRED CPIAUCSL
2020-09	259.997	FRED CPIAUCSL
2020-10	260.319	FRED CPIAUCSL
2020-11	260.911	FRED CPIAUCSL
2020-12	262.045	FRED CPIAUCSL
2021-01	262.687	FRED CPIAUCSL
2021-02	263.579	FRED CPIAUCSL
2021-03	264.961	FRED CPIAUCSL
2021-04	266.614	FRED CPIAUCSL
2021-05	268.383	FRED CPIAUCSL
2021-06	270.654	FRED CPIAUCSL
2021-07	271.903	FRED CPIAUCSL
2021-08	272.676	FRED CPIAUCSL
2021-09	273.910	FRED CPIAUCSL
2021-10	276.550	FRED CPIAUCSL
2021-11	278.919	FRED CPIAUCSL
2021-12	280.845	FRED CPIAUCSL
2022-01	282.543	FRED CPIAUCSL
2022-02	284.500	FRED CPIAUCSL
2022-03	287.674	FRED CPIAUCSL
2022-04	288.561	FRED CPIAUCSL
2022-05	291.298	FRED CPIAUCSL
2022-06	294.957	FRED CPIAUCSL
2022-07	294.913	FRED CPIAUCSL
2022-08	295.097	FRED CPIAUCSL
2022-09	296.349	FRED CPIAUCSL
2022-10	298.007	FRED CPIAUCSL
2022-11	298.786	FRED CPIAUCSL
2022-12	298.832	FRED CPIAUCSL
2023-01	300.420	FRED CPIAUCSL
2023-02	301.450	FRED CPIAUCSL
2023-03	301.821	FRED CPIAUCSL
2023-04	302.845	FRED CPIAUCSL
2023-05	303.334	FRED CPIAUCSL
2023-06	304.014	FRED CPIAUCSL
2023-07	304.609	FRED CPIAUCSL
2023-08	306.082	FRED CPIAUCSL
2023-09	307.276	FRED CPIAUCSL
2023-10	307.696	FRED CPIAUCSL
2023-11	308.148	FRED CPIAUCSL
2023-12	308.741	FRED CPIAUCSL
2024-01	309.698	FRED CPIAUCSL
2024-02	310.967	FRED CPIAUCSL
2024-03	312.345	FRED CPIAUCSL
2024-04	313.023	FRED CPIAUCSL
2024-05	313.175	FRED CPIAUCSL
2024-06	313.044	FRED CPIAUCSL
2024-07	313.569	FRED CPIAUCSL
2024-08	314.062	FRED CPIAUCSL
2024-09	314.732	FRED CPIAUCSL
2024-10	315.631	FRED CPIAUCSL
2024-11	316.528	FRED CPIAUCSL
2024-12	317.604	FRED CPIAUCSL
2025-01	318.961	FRED CPIAUCSL
2025-02	319.679	FRED CPIAUCSL
2025-03	319.785	FRED CPIAUCSL
2025-04	320.302	FRED CPIAUCSL
2025-05	320.620	FRED CPIAUCSL
2025-06	321.435	FRED CPIAUCSL
2025-07	322.169	FRED CPIAUCSL
2025-08	323.291	FRED CPIAUCSL
2025-09	324.245	FRED CPIAUCSL
2025-10	324.654	INTERPOLATED (BLS did not publish Oct 2025; midpoint of Sep/Nov)
2025-11	325.063	FRED CPIAUCSL
2025-12	326.031	FRED CPIAUCSL
2026-01	326.588	FRED CPIAUCSL
2026-02	327.460	FRED CPIAUCSL
2026-03	330.293	FRED CPIAUCSL
2026-04	332.407	FRED CPIAUCSL
2026-05	333.979	FRED CPIAUCSL
2026-06	332.568	FRED CPIAUCSL
2026-07	332.813	FRED CPIAUCSL
2026-08	334.131	FRED CPIAUCSL
2026-09	336.298	FRED CPIAUCSL
2026-10	336.298	CARRIED FORWARD (not yet published as of 2026-11-01)
\.


--
-- Data for Name: datasets; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.datasets (name, rows, built_at, row_count) FROM stdin;
budget_items	[{"m": "2025-01", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 5640.0, "planned": 5640.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-01", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1836.48, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-01", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-01", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-01", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-01", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-01", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 121.29, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-01", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 47.48, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-01", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-01", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-01", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-01", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 807.66, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-01", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 190.82, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-01", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 142.44, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-01", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-01", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 78.03, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-01", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-01", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 76.21, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-01", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 108.1, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-01", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 115.19, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-01", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 106.15, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-01", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-01", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 5880.0, "planned": 5880.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-01", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2144.27, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-01", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-01", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-01", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-01", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-01", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 117.71, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-01", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 46.43, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-01", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-01", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-01", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-01", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 682.39, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-01", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 156.75, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-01", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 160.65, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-01", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-01", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 31.38, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-01", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-01", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 100.09, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-01", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 141.87, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-01", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 121.96, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-01", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 0.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-01", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-02", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3760.0, "planned": 3760.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-02", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2268.04, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-02", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-02", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-02", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-02", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-02", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 113.92, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-02", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 48.11, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-02", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-02", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-02", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-02", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 744.02, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-02", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 120.53, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-02", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 139.48, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-02", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 158.77, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-02", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 54.67, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-02", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-02", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 109.99, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-02", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 100.8, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-02", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 133.47, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-02", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 0.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-02", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-02", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-02", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2329.6, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-02", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-02", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-02", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": -45.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-02", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-02", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 113.72, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-02", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 52.17, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-02", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-02", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-02", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-02", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 799.51, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-02", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 159.02, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-02", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 116.48, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-02", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 122.17, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-02", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 50.56, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-02", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-02", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 101.57, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-02", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 101.36, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-02", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 112.9, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-02", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 45.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-02", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-03", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3760.0, "planned": 3760.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-03", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1915.85, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-03", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-03", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-03", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-03", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-03", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 100.4, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-03", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 43.14, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-03", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-03", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-03", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-03", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 811.43, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-03", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 136.22, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-03", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 163.88, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-03", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 136.64, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-03", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 58.5, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-03", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-03", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 103.64, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-03", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 125.79, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-03", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 130.54, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-03", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 0.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-03", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-03", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-03", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2120.15, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-03", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-03", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-03", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-03", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-03", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 89.02, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-03", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 47.0, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-03", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-03", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-03", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-03", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 771.7, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-03", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 214.77, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-03", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 115.33, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-03", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 159.52, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-03", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 49.6, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-03", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-03", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 83.62, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-03", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 93.09, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-03", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 105.36, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-03", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 116.19, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-03", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-04", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3760.0, "planned": 3760.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-04", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2072.61, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-04", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-04", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-04", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-04", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-04", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 92.71, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-04", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 50.56, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-04", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-04", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-04", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-04", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 641.94, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-04", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 140.25, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-04", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 112.27, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-04", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 169.96, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-04", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 50.18, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-04", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-04", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 93.03, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-04", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 133.39, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-04", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 125.89, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-04", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 0.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-04", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-04", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-04", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2214.06, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-04", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-04", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-04", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-04", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-04", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 100.41, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-04", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 47.29, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-04", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-04", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-04", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-04", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 743.23, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-04", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 125.73, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-04", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 122.89, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-04", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 117.68, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-04", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 47.28, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-04", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-04", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 105.62, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-04", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 116.23, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-04", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 96.3, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-04", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 90.56, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-04", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-05", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3760.0, "planned": 3760.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-05", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1661.12, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-05", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-05", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-05", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": -40.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-05", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-05", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 111.51, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-05", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 44.86, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-05", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-05", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-05", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-05", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 764.74, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-05", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 165.59, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-05", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 148.57, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-05", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 126.38, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-05", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 56.86, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-05", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-05", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 62.08, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-05", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 95.62, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-05", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 130.03, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-05", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 140.74, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-05", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-05", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-05", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2089.34, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-05", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-05", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-05", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": -50.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-05", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-05", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 91.93, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-05", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 44.3, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-05", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-05", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-05", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-05", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 713.37, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-05", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 207.48, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-05", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 141.35, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-05", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 67.34, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-05", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 70.69, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-05", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-05", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 94.09, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-05", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 126.5, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-05", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 109.3, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-05", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 132.12, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-05", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-06", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3760.0, "planned": 3760.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-06", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1882.57, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-06", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-06", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-06", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-06", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-06", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 88.25, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-06", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 52.0, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-06", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-06", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-06", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-06", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 635.19, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-06", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 184.54, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-06", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 112.92, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-06", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-06", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 32.53, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-06", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-06", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 107.45, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-06", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 135.41, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-06", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 93.88, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-06", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 69.69, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-06", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2026-06", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2026-06", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2240.41, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2026-06", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2026-06", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2026-06", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2026-06", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2026-06", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 86.36, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2026-06", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 51.06, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2026-06", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2026-06", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2026-06", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2026-06", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 726.94, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2026-06", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 187.13, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2026-06", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 150.82, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2026-06", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2026-06", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 43.09, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2026-06", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2026-06", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 59.92, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2026-06", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 118.29, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2026-06", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 91.26, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2026-06", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 97.98, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2026-06", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-07", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-07", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2129.87, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-07", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-07", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-07", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-07", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-07", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 130.8, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-07", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 49.16, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-07", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-07", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-07", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-07", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 767.66, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-07", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 139.7, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-07", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 146.73, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-07", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-07", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 34.33, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-07", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-07", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 95.67, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-07", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 126.82, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-07", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 93.51, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-07", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 92.38, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-07", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-08", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 5880.0, "planned": 5880.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-08", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1972.07, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-08", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-08", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-08", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-08", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-08", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 129.63, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-08", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 48.36, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-08", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-08", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-08", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-08", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 622.14, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-08", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 204.43, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-08", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 116.09, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-08", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-08", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 56.57, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-08", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-08", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 67.79, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-08", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 130.03, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-08", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 118.17, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-08", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 121.22, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-08", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-09", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-09", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2187.58, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-09", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-09", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-09", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-09", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1450.0, "planned": 1450.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-09", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 97.73, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-09", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 44.6, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-09", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-09", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-09", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-09", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 679.05, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-09", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 175.88, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-09", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 118.34, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-09", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 108.03, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-09", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 28.29, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-09", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-09", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 68.27, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-09", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 88.66, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-09", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 86.05, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-09", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 0.0, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-09", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-10", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-10", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 2021.62, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-10", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-10", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-10", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 0.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-10", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-10", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 102.71, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-10", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 45.87, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-10", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-10", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-10", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-10", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 783.85, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-10", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 194.17, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-10", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 137.46, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-10", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 67.22, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-10", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 39.77, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-10", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-10", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 81.13, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-10", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 113.91, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-10", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 93.39, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-10", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 77.56, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-10", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-11", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-11", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1782.94, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-11", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 380.0, "planned": 380.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-11", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-11", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": -60.0, "planned": 100.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-11", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-11", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 89.96, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-11", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 49.87, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-11", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-11", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-11", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-11", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 714.07, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-11", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 174.24, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-11", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 150.39, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-11", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 0.0, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-11", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 74.43, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-11", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-11", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 103.03, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-11", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 117.73, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-11", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 90.71, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-11", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 133.64, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-11", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}, {"m": "2025-12", "flow": "income", "item": "Rosie Paycheck", "group": "Income", "actual": 3920.0, "planned": 3920.0, "category": "Income", "canonical": "Paycheck"}, {"m": "2025-12", "flow": "income", "item": "Sam Contract Income", "group": "Income", "actual": 1644.92, "planned": 1900.0, "category": "Income", "canonical": "Contract Income"}, {"m": "2025-12", "flow": "expense", "item": "Charity", "group": "Giving", "actual": 580.0, "planned": 580.0, "category": "Giving", "canonical": "Generosity"}, {"m": "2025-12", "flow": "expense", "item": "Emergency Fund", "group": "Savings", "actual": 300.0, "planned": 300.0, "category": "Savings", "canonical": "Emergency Fund"}, {"m": "2025-12", "flow": "expense", "item": "Holiday", "group": "Savings", "actual": 380.0, "planned": 380.0, "category": "Savings", "canonical": "Holiday"}, {"m": "2025-12", "flow": "expense", "item": "Rent", "group": "Housing", "actual": 1525.0, "planned": 1525.0, "category": "Housing", "canonical": "Rent"}, {"m": "2025-12", "flow": "expense", "item": "Electric", "group": "Utilities", "actual": 124.34, "planned": 95.0, "category": "Utilities", "canonical": "Electric"}, {"m": "2025-12", "flow": "expense", "item": "Water", "group": "Utilities", "actual": 43.27, "planned": 48.0, "category": "Utilities", "canonical": "Water"}, {"m": "2025-12", "flow": "expense", "item": "Internet", "group": "Utilities", "actual": 65.0, "planned": 65.0, "category": "Utilities", "canonical": "Internet"}, {"m": "2025-12", "flow": "expense", "item": "Renters Insurance", "group": "Insurance", "actual": 22.0, "planned": 22.0, "category": "Insurance", "canonical": "Renters Insurance"}, {"m": "2025-12", "flow": "expense", "item": "Car Insurance", "group": "Insurance", "actual": 118.0, "planned": 118.0, "category": "Insurance", "canonical": "Car Insurance"}, {"m": "2025-12", "flow": "expense", "item": "Groceries", "group": "Food", "actual": 723.46, "planned": 720.0, "category": "Food", "canonical": "Groceries"}, {"m": "2025-12", "flow": "expense", "item": "Eating Out", "group": "Food", "actual": 118.37, "planned": 160.0, "category": "Food", "canonical": "Eating Out"}, {"m": "2025-12", "flow": "expense", "item": "Fuel", "group": "Transportation", "actual": 156.27, "planned": 140.0, "category": "Transportation", "canonical": "Fuel"}, {"m": "2025-12", "flow": "expense", "item": "Car Maintenance", "group": "Transportation", "actual": 157.18, "planned": 60.0, "category": "Transportation", "canonical": "Car Maintenance"}, {"m": "2025-12", "flow": "expense", "item": "Medicine", "group": "Health", "actual": 47.33, "planned": 55.0, "category": "Health", "canonical": "Medicine"}, {"m": "2025-12", "flow": "expense", "item": "Streaming", "group": "Subscriptions", "actual": 32.0, "planned": 32.0, "category": "Subscriptions", "canonical": "Streaming"}, {"m": "2025-12", "flow": "expense", "item": "Household Supplies", "group": "Household", "actual": 64.76, "planned": 85.0, "category": "Household", "canonical": "Household Supplies"}, {"m": "2025-12", "flow": "expense", "item": "Rosie Fun Money", "group": "Personal", "actual": 143.81, "planned": 120.0, "category": "Personal", "canonical": "Rosie Fun Money"}, {"m": "2025-12", "flow": "expense", "item": "Sam Fun Money", "group": "Personal", "actual": 84.33, "planned": 120.0, "category": "Personal", "canonical": "Sam Fun Money"}, {"m": "2025-12", "flow": "expense", "item": "Date Night", "group": "Fun", "actual": 95.98, "planned": 100.0, "category": "Fun", "canonical": "Eating Out"}, {"m": "2025-12", "flow": "debt", "item": "Student Loan", "group": "Debt", "actual": 275.0, "planned": 275.0, "category": "Debt", "canonical": "Student Loan"}]	2026-12-01 21:40:55.487375+00	396
build_meta	[{"cpi_base": 336.298, "cpi_base_month": "2026-10"}]	2026-12-01 21:40:55.487375+00	1
cat_month	[{"m": "2025-01", "amount": 275.0, "category": "Debt", "amount_real": 289.95}, {"m": "2025-01", "amount": 998.48, "category": "Food", "amount_real": 1052.76}, {"m": "2025-01", "amount": 106.15, "category": "Fun", "amount_real": 111.92}, {"m": "2025-01", "amount": 380.0, "category": "Giving", "amount_real": 400.65}, {"m": "2025-01", "amount": 78.03, "category": "Health", "amount_real": 82.27}, {"m": "2025-01", "amount": 76.21, "category": "Household", "amount_real": 80.35}, {"m": "2025-01", "amount": 1450.0, "category": "Housing", "amount_real": 1528.81}, {"m": "2025-01", "amount": 140.0, "category": "Insurance", "amount_real": 147.61}, {"m": "2025-01", "amount": 223.29, "category": "Personal", "amount_real": 235.42}, {"m": "2025-01", "amount": 300.0, "category": "Savings", "amount_real": 316.31}, {"m": "2025-01", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.74}, {"m": "2025-01", "amount": 142.44, "category": "Transportation", "amount_real": 150.17}, {"m": "2025-01", "amount": 233.77, "category": "Utilities", "amount_real": 246.47}, {"m": "2025-02", "amount": 275.0, "category": "Debt", "amount_real": 289.3}, {"m": "2025-02", "amount": 864.55, "category": "Food", "amount_real": 909.48}, {"m": "2025-02", "amount": 380.0, "category": "Giving", "amount_real": 399.75}, {"m": "2025-02", "amount": 54.67, "category": "Health", "amount_real": 57.51}, {"m": "2025-02", "amount": 109.99, "category": "Household", "amount_real": 115.71}, {"m": "2025-02", "amount": 1450.0, "category": "Housing", "amount_real": 1525.38}, {"m": "2025-02", "amount": 140.0, "category": "Insurance", "amount_real": 147.27}, {"m": "2025-02", "amount": 234.27, "category": "Personal", "amount_real": 246.46}, {"m": "2025-02", "amount": 300.0, "category": "Savings", "amount_real": 315.6}, {"m": "2025-02", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.66}, {"m": "2025-02", "amount": 298.25, "category": "Transportation", "amount_real": 313.75}, {"m": "2025-02", "amount": 227.03, "category": "Utilities", "amount_real": 238.83}, {"m": "2025-03", "amount": 275.0, "category": "Debt", "amount_real": 289.2}, {"m": "2025-03", "amount": 947.65, "category": "Food", "amount_real": 996.57}, {"m": "2025-03", "amount": 380.0, "category": "Giving", "amount_real": 399.62}, {"m": "2025-03", "amount": 58.5, "category": "Health", "amount_real": 61.52}, {"m": "2025-03", "amount": 103.64, "category": "Household", "amount_real": 108.99}, {"m": "2025-03", "amount": 1450.0, "category": "Housing", "amount_real": 1524.87}, {"m": "2025-03", "amount": 140.0, "category": "Insurance", "amount_real": 147.23}, {"m": "2025-03", "amount": 256.33, "category": "Personal", "amount_real": 269.56}, {"m": "2025-03", "amount": 300.0, "category": "Savings", "amount_real": 315.49}, {"m": "2025-03", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.65}, {"m": "2025-03", "amount": 300.52, "category": "Transportation", "amount_real": 316.04}, {"m": "2025-03", "amount": 208.54, "category": "Utilities", "amount_real": 219.31}, {"m": "2025-04", "amount": 275.0, "category": "Debt", "amount_real": 288.73}, {"m": "2025-04", "amount": 782.19, "category": "Food", "amount_real": 821.27}, {"m": "2025-04", "amount": 380.0, "category": "Giving", "amount_real": 398.98}, {"m": "2025-04", "amount": 50.18, "category": "Health", "amount_real": 52.69}, {"m": "2025-04", "amount": 93.03, "category": "Household", "amount_real": 97.68}, {"m": "2025-04", "amount": 1450.0, "category": "Housing", "amount_real": 1522.41}, {"m": "2025-04", "amount": 140.0, "category": "Insurance", "amount_real": 146.99}, {"m": "2025-04", "amount": 259.28, "category": "Personal", "amount_real": 272.23}, {"m": "2025-04", "amount": 300.0, "category": "Savings", "amount_real": 314.98}, {"m": "2025-04", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.6}, {"m": "2025-04", "amount": 282.23, "category": "Transportation", "amount_real": 296.33}, {"m": "2025-04", "amount": 208.27, "category": "Utilities", "amount_real": 218.67}, {"m": "2025-05", "amount": 275.0, "category": "Debt", "amount_real": 288.45}, {"m": "2025-05", "amount": 930.33, "category": "Food", "amount_real": 975.82}, {"m": "2025-05", "amount": 140.74, "category": "Fun", "amount_real": 147.63}, {"m": "2025-05", "amount": 380.0, "category": "Giving", "amount_real": 398.58}, {"m": "2025-05", "amount": 56.86, "category": "Health", "amount_real": 59.64}, {"m": "2025-05", "amount": 62.08, "category": "Household", "amount_real": 65.12}, {"m": "2025-05", "amount": 1450.0, "category": "Housing", "amount_real": 1520.9}, {"m": "2025-05", "amount": 140.0, "category": "Insurance", "amount_real": 146.85}, {"m": "2025-05", "amount": 225.65, "category": "Personal", "amount_real": 236.68}, {"m": "2025-05", "amount": 260.0, "category": "Savings", "amount_real": 272.71}, {"m": "2025-05", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.57}, {"m": "2025-05", "amount": 274.95, "category": "Transportation", "amount_real": 288.39}, {"m": "2025-05", "amount": 221.37, "category": "Utilities", "amount_real": 232.19}, {"m": "2025-06", "amount": 275.0, "category": "Debt", "amount_real": 287.72}, {"m": "2025-06", "amount": 819.73, "category": "Food", "amount_real": 857.62}, {"m": "2025-06", "amount": 69.69, "category": "Fun", "amount_real": 72.91}, {"m": "2025-06", "amount": 380.0, "category": "Giving", "amount_real": 397.57}, {"m": "2025-06", "amount": 32.53, "category": "Health", "amount_real": 34.03}, {"m": "2025-06", "amount": 107.45, "category": "Household", "amount_real": 112.42}, {"m": "2025-06", "amount": 1450.0, "category": "Housing", "amount_real": 1517.05}, {"m": "2025-06", "amount": 140.0, "category": "Insurance", "amount_real": 146.48}, {"m": "2025-06", "amount": 229.29, "category": "Personal", "amount_real": 239.89}, {"m": "2025-06", "amount": 300.0, "category": "Savings", "amount_real": 313.87}, {"m": "2025-06", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.48}, {"m": "2025-06", "amount": 112.92, "category": "Transportation", "amount_real": 118.14}, {"m": "2025-06", "amount": 205.25, "category": "Utilities", "amount_real": 214.74}, {"m": "2025-07", "amount": 275.0, "category": "Debt", "amount_real": 287.06}, {"m": "2025-07", "amount": 907.36, "category": "Food", "amount_real": 947.14}, {"m": "2025-07", "amount": 92.38, "category": "Fun", "amount_real": 96.43}, {"m": "2025-07", "amount": 380.0, "category": "Giving", "amount_real": 396.66}, {"m": "2025-07", "amount": 34.33, "category": "Health", "amount_real": 35.84}, {"m": "2025-07", "amount": 95.67, "category": "Household", "amount_real": 99.86}, {"m": "2025-07", "amount": 1450.0, "category": "Housing", "amount_real": 1513.59}, {"m": "2025-07", "amount": 140.0, "category": "Insurance", "amount_real": 146.13}, {"m": "2025-07", "amount": 220.33, "category": "Personal", "amount_real": 230.01}, {"m": "2025-07", "amount": 300.0, "category": "Savings", "amount_real": 313.16}, {"m": "2025-07", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.4}, {"m": "2025-07", "amount": 146.73, "category": "Transportation", "amount_real": 153.17}, {"m": "2025-07", "amount": 244.96, "category": "Utilities", "amount_real": 255.71}, {"m": "2025-08", "amount": 275.0, "category": "Debt", "amount_real": 286.06}, {"m": "2025-08", "amount": 826.57, "category": "Food", "amount_real": 859.83}, {"m": "2025-08", "amount": 121.22, "category": "Fun", "amount_real": 126.1}, {"m": "2025-08", "amount": 380.0, "category": "Giving", "amount_real": 395.29}, {"m": "2025-08", "amount": 56.57, "category": "Health", "amount_real": 58.85}, {"m": "2025-08", "amount": 67.79, "category": "Household", "amount_real": 70.52}, {"m": "2025-08", "amount": 1450.0, "category": "Housing", "amount_real": 1508.34}, {"m": "2025-08", "amount": 140.0, "category": "Insurance", "amount_real": 145.64}, {"m": "2025-08", "amount": 248.2, "category": "Personal", "amount_real": 258.18}, {"m": "2025-08", "amount": 300.0, "category": "Savings", "amount_real": 312.07}, {"m": "2025-08", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.29}, {"m": "2025-08", "amount": 116.09, "category": "Transportation", "amount_real": 120.76}, {"m": "2025-08", "amount": 242.99, "category": "Utilities", "amount_real": 252.78}, {"m": "2025-09", "amount": 275.0, "category": "Debt", "amount_real": 285.22}, {"m": "2025-09", "amount": 854.93, "category": "Food", "amount_real": 886.71}, {"m": "2025-09", "amount": 380.0, "category": "Giving", "amount_real": 394.13}, {"m": "2025-09", "amount": 28.29, "category": "Health", "amount_real": 29.34}, {"m": "2025-09", "amount": 68.27, "category": "Household", "amount_real": 70.81}, {"m": "2025-09", "amount": 1450.0, "category": "Housing", "amount_real": 1503.9}, {"m": "2025-09", "amount": 140.0, "category": "Insurance", "amount_real": 145.21}, {"m": "2025-09", "amount": 174.71, "category": "Personal", "amount_real": 181.2}, {"m": "2025-09", "amount": 300.0, "category": "Savings", "amount_real": 311.15}, {"m": "2025-09", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.19}, {"m": "2025-09", "amount": 226.37, "category": "Transportation", "amount_real": 234.79}, {"m": "2025-09", "amount": 207.33, "category": "Utilities", "amount_real": 215.04}, {"m": "2025-10", "amount": 275.0, "category": "Debt", "amount_real": 284.86}, {"m": "2025-10", "amount": 978.02, "category": "Food", "amount_real": 1013.1}, {"m": "2025-10", "amount": 77.56, "category": "Fun", "amount_real": 80.34}, {"m": "2025-10", "amount": 380.0, "category": "Giving", "amount_real": 393.63}, {"m": "2025-10", "amount": 39.77, "category": "Health", "amount_real": 41.2}, {"m": "2025-10", "amount": 81.13, "category": "Household", "amount_real": 84.04}, {"m": "2025-10", "amount": 1525.0, "category": "Housing", "amount_real": 1579.7}, {"m": "2025-10", "amount": 140.0, "category": "Insurance", "amount_real": 145.02}, {"m": "2025-10", "amount": 207.3, "category": "Personal", "amount_real": 214.73}, {"m": "2025-10", "amount": 300.0, "category": "Savings", "amount_real": 310.76}, {"m": "2025-10", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.15}, {"m": "2025-10", "amount": 204.68, "category": "Transportation", "amount_real": 212.02}, {"m": "2025-10", "amount": 213.58, "category": "Utilities", "amount_real": 221.24}, {"m": "2025-11", "amount": 275.0, "category": "Debt", "amount_real": 284.5}, {"m": "2025-11", "amount": 888.31, "category": "Food", "amount_real": 918.99}, {"m": "2025-11", "amount": 133.64, "category": "Fun", "amount_real": 138.26}, {"m": "2025-11", "amount": 380.0, "category": "Giving", "amount_real": 393.13}, {"m": "2025-11", "amount": 74.43, "category": "Health", "amount_real": 77.01}, {"m": "2025-11", "amount": 103.03, "category": "Household", "amount_real": 106.59}, {"m": "2025-11", "amount": 1525.0, "category": "Housing", "amount_real": 1577.71}, {"m": "2025-11", "amount": 140.0, "category": "Insurance", "amount_real": 144.84}, {"m": "2025-11", "amount": 208.44, "category": "Personal", "amount_real": 215.65}, {"m": "2025-11", "amount": 240.0, "category": "Savings", "amount_real": 248.3}, {"m": "2025-11", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.1}, {"m": "2025-11", "amount": 150.39, "category": "Transportation", "amount_real": 155.59}, {"m": "2025-11", "amount": 204.83, "category": "Utilities", "amount_real": 211.91}, {"m": "2025-12", "amount": 275.0, "category": "Debt", "amount_real": 283.66}, {"m": "2025-12", "amount": 841.83, "category": "Food", "amount_real": 868.35}, {"m": "2025-12", "amount": 95.98, "category": "Fun", "amount_real": 99.0}, {"m": "2025-12", "amount": 580.0, "category": "Giving", "amount_real": 598.27}, {"m": "2025-12", "amount": 47.33, "category": "Health", "amount_real": 48.82}, {"m": "2025-12", "amount": 64.76, "category": "Household", "amount_real": 66.8}, {"m": "2025-12", "amount": 1525.0, "category": "Housing", "amount_real": 1573.02}, {"m": "2025-12", "amount": 140.0, "category": "Insurance", "amount_real": 144.41}, {"m": "2025-12", "amount": 228.14, "category": "Personal", "amount_real": 235.33}, {"m": "2025-12", "amount": 680.0, "category": "Savings", "amount_real": 701.42}, {"m": "2025-12", "amount": 32.0, "category": "Subscriptions", "amount_real": 33.0}, {"m": "2025-12", "amount": 313.45, "category": "Transportation", "amount_real": 323.32}, {"m": "2025-12", "amount": 232.61, "category": "Utilities", "amount_real": 239.94}, {"m": "2026-01", "amount": 275.0, "category": "Debt", "amount_real": 283.18}, {"m": "2026-01", "amount": 839.14, "category": "Food", "amount_real": 864.1}, {"m": "2026-01", "amount": 380.0, "category": "Giving", "amount_real": 391.3}, {"m": "2026-01", "amount": 31.38, "category": "Health", "amount_real": 32.31}, {"m": "2026-01", "amount": 100.09, "category": "Household", "amount_real": 103.07}, {"m": "2026-01", "amount": 1525.0, "category": "Housing", "amount_real": 1570.34}, {"m": "2026-01", "amount": 140.0, "category": "Insurance", "amount_real": 144.16}, {"m": "2026-01", "amount": 263.83, "category": "Personal", "amount_real": 271.68}, {"m": "2026-01", "amount": 300.0, "category": "Savings", "amount_real": 308.92}, {"m": "2026-01", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.95}, {"m": "2026-01", "amount": 160.65, "category": "Transportation", "amount_real": 165.44}, {"m": "2026-01", "amount": 229.14, "category": "Utilities", "amount_real": 235.95}, {"m": "2026-02", "amount": 275.0, "category": "Debt", "amount_real": 282.42}, {"m": "2026-02", "amount": 958.53, "category": "Food", "amount_real": 984.41}, {"m": "2026-02", "amount": 45.0, "category": "Fun", "amount_real": 46.21}, {"m": "2026-02", "amount": 380.0, "category": "Giving", "amount_real": 390.26}, {"m": "2026-02", "amount": 50.56, "category": "Health", "amount_real": 51.92}, {"m": "2026-02", "amount": 101.57, "category": "Household", "amount_real": 104.31}, {"m": "2026-02", "amount": 1525.0, "category": "Housing", "amount_real": 1566.16}, {"m": "2026-02", "amount": 140.0, "category": "Insurance", "amount_real": 143.77}, {"m": "2026-02", "amount": 214.26, "category": "Personal", "amount_real": 220.03}, {"m": "2026-02", "amount": 255.0, "category": "Savings", "amount_real": 261.89}, {"m": "2026-02", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.86}, {"m": "2026-02", "amount": 238.65, "category": "Transportation", "amount_real": 245.1}, {"m": "2026-02", "amount": 230.89, "category": "Utilities", "amount_real": 237.12}, {"m": "2026-03", "amount": 275.0, "category": "Debt", "amount_real": 280.0}, {"m": "2026-03", "amount": 986.47, "category": "Food", "amount_real": 1004.41}, {"m": "2026-03", "amount": 116.19, "category": "Fun", "amount_real": 118.3}, {"m": "2026-03", "amount": 380.0, "category": "Giving", "amount_real": 386.91}, {"m": "2026-03", "amount": 49.6, "category": "Health", "amount_real": 50.5}, {"m": "2026-03", "amount": 83.62, "category": "Household", "amount_real": 85.14}, {"m": "2026-03", "amount": 1525.0, "category": "Housing", "amount_real": 1552.73}, {"m": "2026-03", "amount": 140.0, "category": "Insurance", "amount_real": 142.55}, {"m": "2026-03", "amount": 198.45, "category": "Personal", "amount_real": 202.06}, {"m": "2026-03", "amount": 300.0, "category": "Savings", "amount_real": 305.45}, {"m": "2026-03", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.58}, {"m": "2026-03", "amount": 274.85, "category": "Transportation", "amount_real": 279.85}, {"m": "2026-03", "amount": 201.02, "category": "Utilities", "amount_real": 204.67}, {"m": "2026-04", "amount": 275.0, "category": "Debt", "amount_real": 278.22}, {"m": "2026-04", "amount": 868.96, "category": "Food", "amount_real": 879.12}, {"m": "2026-04", "amount": 90.56, "category": "Fun", "amount_real": 91.62}, {"m": "2026-04", "amount": 380.0, "category": "Giving", "amount_real": 384.45}, {"m": "2026-04", "amount": 47.28, "category": "Health", "amount_real": 47.83}, {"m": "2026-04", "amount": 105.62, "category": "Household", "amount_real": 106.86}, {"m": "2026-04", "amount": 1525.0, "category": "Housing", "amount_real": 1542.85}, {"m": "2026-04", "amount": 140.0, "category": "Insurance", "amount_real": 141.64}, {"m": "2026-04", "amount": 212.53, "category": "Personal", "amount_real": 215.03}, {"m": "2026-04", "amount": 300.0, "category": "Savings", "amount_real": 303.51}, {"m": "2026-04", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.37}, {"m": "2026-04", "amount": 240.57, "category": "Transportation", "amount_real": 243.38}, {"m": "2026-04", "amount": 212.7, "category": "Utilities", "amount_real": 215.19}, {"m": "2026-05", "amount": 275.0, "category": "Debt", "amount_real": 276.91}, {"m": "2026-05", "amount": 920.85, "category": "Food", "amount_real": 927.25}, {"m": "2026-05", "amount": 132.12, "category": "Fun", "amount_real": 133.04}, {"m": "2026-05", "amount": 380.0, "category": "Giving", "amount_real": 382.64}, {"m": "2026-05", "amount": 70.69, "category": "Health", "amount_real": 71.18}, {"m": "2026-05", "amount": 94.09, "category": "Household", "amount_real": 94.74}, {"m": "2026-05", "amount": 1525.0, "category": "Housing", "amount_real": 1535.59}, {"m": "2026-05", "amount": 140.0, "category": "Insurance", "amount_real": 140.97}, {"m": "2026-05", "amount": 235.8, "category": "Personal", "amount_real": 237.43}, {"m": "2026-05", "amount": 250.0, "category": "Savings", "amount_real": 251.73}, {"m": "2026-05", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.22}, {"m": "2026-05", "amount": 208.69, "category": "Transportation", "amount_real": 210.14}, {"m": "2026-05", "amount": 201.23, "category": "Utilities", "amount_real": 202.63}, {"m": "2026-06", "amount": 275.0, "category": "Debt", "amount_real": 278.08}, {"m": "2026-06", "amount": 914.07, "category": "Food", "amount_real": 924.32}, {"m": "2026-06", "amount": 97.98, "category": "Fun", "amount_real": 99.08}, {"m": "2026-06", "amount": 380.0, "category": "Giving", "amount_real": 384.26}, {"m": "2026-06", "amount": 43.09, "category": "Health", "amount_real": 43.57}, {"m": "2026-06", "amount": 59.92, "category": "Household", "amount_real": 60.58}, {"m": "2026-06", "amount": 1525.0, "category": "Housing", "amount_real": 1542.1}, {"m": "2026-06", "amount": 140.0, "category": "Insurance", "amount_real": 141.57}, {"m": "2026-06", "amount": 209.55, "category": "Personal", "amount_real": 211.89}, {"m": "2026-06", "amount": 300.0, "category": "Savings", "amount_real": 303.36}, {"m": "2026-06", "amount": 32.0, "category": "Subscriptions", "amount_real": 32.36}, {"m": "2026-06", "amount": 150.82, "category": "Transportation", "amount_real": 152.51}, {"m": "2026-06", "amount": 202.42, "category": "Utilities", "amount_real": 204.69}]	2026-12-01 21:40:55.487375+00	229
cat_year	[{"y": "2025", "amount": 3300.0, "category": "Debt", "amount_real": 3444.71}, {"y": "2025", "amount": 10639.95, "category": "Food", "amount_real": 11107.64}, {"y": "2025", "amount": 837.36, "category": "Fun", "amount_real": 872.59}, {"y": "2025", "amount": 4760.0, "category": "Giving", "amount_real": 4966.26}, {"y": "2025", "amount": 611.49, "category": "Health", "amount_real": 638.72}, {"y": "2025", "amount": 1033.05, "category": "Household", "amount_real": 1078.89}, {"y": "2025", "amount": 17625.0, "category": "Housing", "amount_real": 18395.68}, {"y": "2025", "amount": 1680.0, "category": "Insurance", "amount_real": 1753.68}, {"y": "2025", "amount": 2715.23, "category": "Personal", "amount_real": 2835.34}, {"y": "2025", "amount": 3880.0, "category": "Savings", "amount_real": 4045.82}, {"y": "2025", "amount": 384.0, "category": "Subscriptions", "amount_real": 400.83}, {"y": "2025", "amount": 2569.02, "category": "Transportation", "amount_real": 2682.47}, {"y": "2025", "amount": 2650.53, "category": "Utilities", "amount_real": 2766.83}, {"y": "2026", "amount": 1650.0, "category": "Debt", "amount_real": 1678.81}, {"y": "2026", "amount": 5488.02, "category": "Food", "amount_real": 5583.61}, {"y": "2026", "amount": 481.85, "category": "Fun", "amount_real": 488.25}, {"y": "2026", "amount": 2280.0, "category": "Giving", "amount_real": 2319.82}, {"y": "2026", "amount": 292.6, "category": "Health", "amount_real": 297.31}, {"y": "2026", "amount": 544.91, "category": "Household", "amount_real": 554.7}, {"y": "2026", "amount": 9150.0, "category": "Housing", "amount_real": 9309.77}, {"y": "2026", "amount": 840.0, "category": "Insurance", "amount_real": 854.66}, {"y": "2026", "amount": 1334.42, "category": "Personal", "amount_real": 1358.12}, {"y": "2026", "amount": 1705.0, "category": "Savings", "amount_real": 1734.86}, {"y": "2026", "amount": 192.0, "category": "Subscriptions", "amount_real": 195.34}, {"y": "2026", "amount": 1274.23, "category": "Transportation", "amount_real": 1296.42}, {"y": "2026", "amount": 1277.4, "category": "Utilities", "amount_real": 1300.25}]	2026-12-01 21:40:55.487375+00	26
cpi	[{"cpi": 247.805, "month": "2017-12", "source": "FRED CPIAUCSL"}, {"cpi": 248.859, "month": "2018-01", "source": "FRED CPIAUCSL"}, {"cpi": 249.529, "month": "2018-02", "source": "FRED CPIAUCSL"}, {"cpi": 249.577, "month": "2018-03", "source": "FRED CPIAUCSL"}, {"cpi": 250.227, "month": "2018-04", "source": "FRED CPIAUCSL"}, {"cpi": 250.792, "month": "2018-05", "source": "FRED CPIAUCSL"}, {"cpi": 251.018, "month": "2018-06", "source": "FRED CPIAUCSL"}, {"cpi": 251.214, "month": "2018-07", "source": "FRED CPIAUCSL"}, {"cpi": 251.663, "month": "2018-08", "source": "FRED CPIAUCSL"}, {"cpi": 252.182, "month": "2018-09", "source": "FRED CPIAUCSL"}, {"cpi": 252.772, "month": "2018-10", "source": "FRED CPIAUCSL"}, {"cpi": 252.594, "month": "2018-11", "source": "FRED CPIAUCSL"}, {"cpi": 252.767, "month": "2018-12", "source": "FRED CPIAUCSL"}, {"cpi": 252.561, "month": "2019-01", "source": "FRED CPIAUCSL"}, {"cpi": 253.319, "month": "2019-02", "source": "FRED CPIAUCSL"}, {"cpi": 254.277, "month": "2019-03", "source": "FRED CPIAUCSL"}, {"cpi": 255.233, "month": "2019-04", "source": "FRED CPIAUCSL"}, {"cpi": 255.296, "month": "2019-05", "source": "FRED CPIAUCSL"}, {"cpi": 255.213, "month": "2019-06", "source": "FRED CPIAUCSL"}, {"cpi": 255.802, "month": "2019-07", "source": "FRED CPIAUCSL"}, {"cpi": 256.036, "month": "2019-08", "source": "FRED CPIAUCSL"}, {"cpi": 256.43, "month": "2019-09", "source": "FRED CPIAUCSL"}, {"cpi": 257.155, "month": "2019-10", "source": "FRED CPIAUCSL"}, {"cpi": 257.879, "month": "2019-11", "source": "FRED CPIAUCSL"}, {"cpi": 258.63, "month": "2019-12", "source": "FRED CPIAUCSL"}, {"cpi": 259.127, "month": "2020-01", "source": "FRED CPIAUCSL"}, {"cpi": 259.25, "month": "2020-02", "source": "FRED CPIAUCSL"}, {"cpi": 258.076, "month": "2020-03", "source": "FRED CPIAUCSL"}, {"cpi": 256.032, "month": "2020-04", "source": "FRED CPIAUCSL"}, {"cpi": 255.802, "month": "2020-05", "source": "FRED CPIAUCSL"}, {"cpi": 257.042, "month": "2020-06", "source": "FRED CPIAUCSL"}, {"cpi": 258.352, "month": "2020-07", "source": "FRED CPIAUCSL"}, {"cpi": 259.316, "month": "2020-08", "source": "FRED CPIAUCSL"}, {"cpi": 259.997, "month": "2020-09", "source": "FRED CPIAUCSL"}, {"cpi": 260.319, "month": "2020-10", "source": "FRED CPIAUCSL"}, {"cpi": 260.911, "month": "2020-11", "source": "FRED CPIAUCSL"}, {"cpi": 262.045, "month": "2020-12", "source": "FRED CPIAUCSL"}, {"cpi": 262.687, "month": "2021-01", "source": "FRED CPIAUCSL"}, {"cpi": 263.579, "month": "2021-02", "source": "FRED CPIAUCSL"}, {"cpi": 264.961, "month": "2021-03", "source": "FRED CPIAUCSL"}, {"cpi": 266.614, "month": "2021-04", "source": "FRED CPIAUCSL"}, {"cpi": 268.383, "month": "2021-05", "source": "FRED CPIAUCSL"}, {"cpi": 270.654, "month": "2021-06", "source": "FRED CPIAUCSL"}, {"cpi": 271.903, "month": "2021-07", "source": "FRED CPIAUCSL"}, {"cpi": 272.676, "month": "2021-08", "source": "FRED CPIAUCSL"}, {"cpi": 273.91, "month": "2021-09", "source": "FRED CPIAUCSL"}, {"cpi": 276.55, "month": "2021-10", "source": "FRED CPIAUCSL"}, {"cpi": 278.919, "month": "2021-11", "source": "FRED CPIAUCSL"}, {"cpi": 280.845, "month": "2021-12", "source": "FRED CPIAUCSL"}, {"cpi": 282.543, "month": "2022-01", "source": "FRED CPIAUCSL"}, {"cpi": 284.5, "month": "2022-02", "source": "FRED CPIAUCSL"}, {"cpi": 287.674, "month": "2022-03", "source": "FRED CPIAUCSL"}, {"cpi": 288.561, "month": "2022-04", "source": "FRED CPIAUCSL"}, {"cpi": 291.298, "month": "2022-05", "source": "FRED CPIAUCSL"}, {"cpi": 294.957, "month": "2022-06", "source": "FRED CPIAUCSL"}, {"cpi": 294.913, "month": "2022-07", "source": "FRED CPIAUCSL"}, {"cpi": 295.097, "month": "2022-08", "source": "FRED CPIAUCSL"}, {"cpi": 296.349, "month": "2022-09", "source": "FRED CPIAUCSL"}, {"cpi": 298.007, "month": "2022-10", "source": "FRED CPIAUCSL"}, {"cpi": 298.786, "month": "2022-11", "source": "FRED CPIAUCSL"}, {"cpi": 298.832, "month": "2022-12", "source": "FRED CPIAUCSL"}, {"cpi": 300.42, "month": "2023-01", "source": "FRED CPIAUCSL"}, {"cpi": 301.45, "month": "2023-02", "source": "FRED CPIAUCSL"}, {"cpi": 301.821, "month": "2023-03", "source": "FRED CPIAUCSL"}, {"cpi": 302.845, "month": "2023-04", "source": "FRED CPIAUCSL"}, {"cpi": 303.334, "month": "2023-05", "source": "FRED CPIAUCSL"}, {"cpi": 304.014, "month": "2023-06", "source": "FRED CPIAUCSL"}, {"cpi": 304.609, "month": "2023-07", "source": "FRED CPIAUCSL"}, {"cpi": 306.082, "month": "2023-08", "source": "FRED CPIAUCSL"}, {"cpi": 307.276, "month": "2023-09", "source": "FRED CPIAUCSL"}, {"cpi": 307.696, "month": "2023-10", "source": "FRED CPIAUCSL"}, {"cpi": 308.148, "month": "2023-11", "source": "FRED CPIAUCSL"}, {"cpi": 308.741, "month": "2023-12", "source": "FRED CPIAUCSL"}, {"cpi": 309.698, "month": "2024-01", "source": "FRED CPIAUCSL"}, {"cpi": 310.967, "month": "2024-02", "source": "FRED CPIAUCSL"}, {"cpi": 312.345, "month": "2024-03", "source": "FRED CPIAUCSL"}, {"cpi": 313.023, "month": "2024-04", "source": "FRED CPIAUCSL"}, {"cpi": 313.175, "month": "2024-05", "source": "FRED CPIAUCSL"}, {"cpi": 313.044, "month": "2024-06", "source": "FRED CPIAUCSL"}, {"cpi": 313.569, "month": "2024-07", "source": "FRED CPIAUCSL"}, {"cpi": 314.062, "month": "2024-08", "source": "FRED CPIAUCSL"}, {"cpi": 314.732, "month": "2024-09", "source": "FRED CPIAUCSL"}, {"cpi": 315.631, "month": "2024-10", "source": "FRED CPIAUCSL"}, {"cpi": 316.528, "month": "2024-11", "source": "FRED CPIAUCSL"}, {"cpi": 317.604, "month": "2024-12", "source": "FRED CPIAUCSL"}, {"cpi": 318.961, "month": "2025-01", "source": "FRED CPIAUCSL"}, {"cpi": 319.679, "month": "2025-02", "source": "FRED CPIAUCSL"}, {"cpi": 319.785, "month": "2025-03", "source": "FRED CPIAUCSL"}, {"cpi": 320.302, "month": "2025-04", "source": "FRED CPIAUCSL"}, {"cpi": 320.62, "month": "2025-05", "source": "FRED CPIAUCSL"}, {"cpi": 321.435, "month": "2025-06", "source": "FRED CPIAUCSL"}, {"cpi": 322.169, "month": "2025-07", "source": "FRED CPIAUCSL"}, {"cpi": 323.291, "month": "2025-08", "source": "FRED CPIAUCSL"}, {"cpi": 324.245, "month": "2025-09", "source": "FRED CPIAUCSL"}, {"cpi": 324.654, "month": "2025-10", "source": "INTERPOLATED (BLS did not publish Oct 2025; midpoint of Sep/Nov)"}, {"cpi": 325.063, "month": "2025-11", "source": "FRED CPIAUCSL"}, {"cpi": 326.031, "month": "2025-12", "source": "FRED CPIAUCSL"}, {"cpi": 326.588, "month": "2026-01", "source": "FRED CPIAUCSL"}, {"cpi": 327.46, "month": "2026-02", "source": "FRED CPIAUCSL"}, {"cpi": 330.293, "month": "2026-03", "source": "FRED CPIAUCSL"}, {"cpi": 332.407, "month": "2026-04", "source": "FRED CPIAUCSL"}, {"cpi": 333.979, "month": "2026-05", "source": "FRED CPIAUCSL"}, {"cpi": 332.568, "month": "2026-06", "source": "FRED CPIAUCSL"}, {"cpi": 332.813, "month": "2026-07", "source": "FRED CPIAUCSL"}, {"cpi": 334.131, "month": "2026-08", "source": "FRED CPIAUCSL"}, {"cpi": 336.298, "month": "2026-09", "source": "FRED CPIAUCSL"}, {"cpi": 336.298, "month": "2026-10", "source": "CARRIED FORWARD (not yet published as of 2026-11-01)"}]	2026-12-01 21:40:55.487375+00	107
debts	[{"item": "Student Loan", "last": "2026-06", "first": "2025-01", "total": 4950.0, "months": 18}]	2026-12-01 21:40:55.487375+00	1
employer	[{"m": "2025-01", "n": 3, "amount": 5640.0, "employer": "Hobbiton Mill"}, {"m": "2025-02", "n": 2, "amount": 3760.0, "employer": "Hobbiton Mill"}, {"m": "2025-03", "n": 2, "amount": 3760.0, "employer": "Hobbiton Mill"}, {"m": "2025-04", "n": 2, "amount": 3760.0, "employer": "Hobbiton Mill"}, {"m": "2025-05", "n": 2, "amount": 3760.0, "employer": "Hobbiton Mill"}, {"m": "2025-06", "n": 2, "amount": 3760.0, "employer": "Hobbiton Mill"}, {"m": "2025-07", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2025-08", "n": 3, "amount": 5880.0, "employer": "Hobbiton Mill"}, {"m": "2025-09", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2025-10", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2025-11", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2025-12", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2026-01", "n": 3, "amount": 5880.0, "employer": "Hobbiton Mill"}, {"m": "2026-02", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2026-03", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2026-04", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2026-05", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}, {"m": "2026-06", "n": 2, "amount": 3920.0, "employer": "Hobbiton Mill"}]	2026-12-01 21:40:55.487375+00	18
events	[{"m": "2025-03", "label": "Sam takes on garden contracts"}, {"m": "2025-07", "label": "Rosie promoted at Hobbiton Mill"}, {"m": "2025-10", "label": "Moved to a bigger hole, rent goes up"}, {"m": "2026-02", "label": "Elanor is born"}]	2026-12-01 21:40:55.487375+00	4
exclusions	[{"key": "Venmo Pass-Through rows excluded", "item": "Venmo Pass-Through", "kind": "excluded_item", "unit": "rows", "value": 18, "amount": 567.7}, {"key": "Inter-item transfers tagged", "kind": "transfers_tagged", "unit": "rows", "value": 0}, {"key": "Transfers matched as pairs", "kind": "transfers_paired", "unit": "rows", "value": 0}, {"key": "Balancing plugs dropped", "kind": "plugs", "unit": "rows", "value": 0, "detail": ""}, {"key": "Income-typed transfers removed from income", "kind": "income_transfers", "unit": "usd", "value": 0}, {"key": "Family loan inflows removed from income", "kind": "loan_in", "unit": "usd", "value": 0}, {"key": "Family loan repayments removed from spend", "kind": "loan_out", "unit": "usd", "value": 0}, {"key": "Cash moved off-budget, unpaired", "kind": "offbudget", "unit": "usd", "value": 0, "detail": ""}, {"key": "Rows in totals", "kind": "rows_in_totals", "unit": "rows", "value": 816}, {"key": "Rows in ledger", "kind": "rows_total", "unit": "rows", "value": 816}, {"key": "Budget months", "kind": "months", "unit": "months", "value": 18}]	2026-12-01 21:40:55.487375+00	11
goal_config	[{"paycheck_min": 500, "catchall_items": ["Emergency Fund", "Generosity", "Holiday"], "savings_groups": ["Savings"], "giving_categories": ["Giving"], "housing_categories": ["Housing", "Utilities"]}]	2026-12-01 21:40:55.487375+00	1
goals	[{"key": "giving_floor", "note": "Never below this share of gross.", "unit": "share of gross", "label": "Giving floor", "value": 0.05, "confirmed_at": null}, {"key": "giving_target", "note": "Work toward this share of gross.", "unit": "share of gross", "label": "Giving target", "value": 0.07, "confirmed_at": null}, {"key": "gross_annual", "note": "Invented for the sample household.", "unit": "usd", "label": "Gross salary, annual", "value": 78000.0, "confirmed_at": null}, {"key": "housing_cap", "note": "Housing and utilities over net paychecks.", "unit": "share of take-home", "label": "Housing cap", "value": 0.35, "confirmed_at": null}, {"key": "investing_per_paycheck", "note": "Deposited outside the budget app; not in the exports.", "unit": "usd", "label": "Investing per paycheck", "value": 150.0, "confirmed_at": null}, {"key": "joy_target", "note": "Share of gross planned into the Savings group.", "unit": "share of gross", "label": "Savings target", "value": 0.04, "confirmed_at": null}, {"key": "pay_frequency", "note": "26 = every two weeks; two or three months carry three paychecks.", "unit": "paychecks/yr", "label": "Pay frequency", "value": 26.0, "confirmed_at": null}]	2026-12-01 21:40:55.487375+00	7
item_year	[{"y": "2025", "item": "Student Loan", "amount": 3300.0, "category": "Debt"}, {"y": "2026", "item": "Student Loan", "amount": 1650.0, "category": "Debt"}, {"y": "2025", "item": "Eating Out", "amount": 1944.74, "category": "Food"}, {"y": "2026", "item": "Eating Out", "amount": 1050.88, "category": "Food"}, {"y": "2025", "item": "Groceries", "amount": 8695.21, "category": "Food"}, {"y": "2026", "item": "Groceries", "amount": 4437.14, "category": "Food"}, {"y": "2025", "item": "Eating Out", "amount": 837.36, "category": "Fun"}, {"y": "2026", "item": "Eating Out", "amount": 481.85, "category": "Fun"}, {"y": "2025", "item": "Generosity", "amount": 4760.0, "category": "Giving"}, {"y": "2026", "item": "Generosity", "amount": 2280.0, "category": "Giving"}, {"y": "2025", "item": "Medicine", "amount": 611.49, "category": "Health"}, {"y": "2026", "item": "Medicine", "amount": 292.6, "category": "Health"}, {"y": "2025", "item": "Household Supplies", "amount": 1033.05, "category": "Household"}, {"y": "2026", "item": "Household Supplies", "amount": 544.91, "category": "Household"}, {"y": "2025", "item": "Rent", "amount": 17625.0, "category": "Housing"}, {"y": "2026", "item": "Rent", "amount": 9150.0, "category": "Housing"}, {"y": "2025", "item": "Car Insurance", "amount": 1416.0, "category": "Insurance"}, {"y": "2026", "item": "Car Insurance", "amount": 708.0, "category": "Insurance"}, {"y": "2025", "item": "Renters Insurance", "amount": 264.0, "category": "Insurance"}, {"y": "2026", "item": "Renters Insurance", "amount": 132.0, "category": "Insurance"}, {"y": "2025", "item": "Rosie Fun Money", "amount": 1420.07, "category": "Personal"}, {"y": "2026", "item": "Rosie Fun Money", "amount": 697.34, "category": "Personal"}, {"y": "2025", "item": "Sam Fun Money", "amount": 1295.16, "category": "Personal"}, {"y": "2026", "item": "Sam Fun Money", "amount": 637.08, "category": "Personal"}, {"y": "2025", "item": "Emergency Fund", "amount": 3600.0, "category": "Savings"}, {"y": "2026", "item": "Emergency Fund", "amount": 1800.0, "category": "Savings"}, {"y": "2025", "item": "Holiday", "amount": 280.0, "category": "Savings"}, {"y": "2026", "item": "Holiday", "amount": -95.0, "category": "Savings"}, {"y": "2025", "item": "Streaming", "amount": 384.0, "category": "Subscriptions"}, {"y": "2026", "item": "Streaming", "amount": 192.0, "category": "Subscriptions"}, {"y": "2025", "item": "Car Maintenance", "amount": 924.18, "category": "Transportation"}, {"y": "2026", "item": "Car Maintenance", "amount": 466.71, "category": "Transportation"}, {"y": "2025", "item": "Fuel", "amount": 1644.84, "category": "Transportation"}, {"y": "2026", "item": "Fuel", "amount": 807.52, "category": "Transportation"}, {"y": "2025", "item": "Electric", "amount": 1303.25, "category": "Utilities"}, {"y": "2026", "item": "Electric", "amount": 599.15, "category": "Utilities"}, {"y": "2025", "item": "Internet", "amount": 780.0, "category": "Utilities"}, {"y": "2026", "item": "Internet", "amount": 390.0, "category": "Utilities"}, {"y": "2025", "item": "Water", "amount": 567.28, "category": "Utilities"}, {"y": "2026", "item": "Water", "amount": 288.25, "category": "Utilities"}]	2026-12-01 21:40:55.487375+00	40
monthly	[{"m": "2025-01", "net": 3041.11, "debt": 275.0, "spend": 4160.37, "income": 7476.48, "net_real": 3206.44, "debt_real": 289.95, "spend_real": 4386.48, "income_real": 7882.87}, {"m": "2025-02", "net": 1662.28, "debt": 275.0, "spend": 4090.76, "income": 6028.04, "net_real": 1748.71, "debt_real": 289.3, "spend_real": 4303.4, "income_real": 6341.41}, {"m": "2025-03", "net": 1223.67, "debt": 275.0, "spend": 4177.18, "income": 5675.85, "net_real": 1286.89, "debt_real": 289.2, "spend_real": 4392.85, "income_real": 5968.94}, {"m": "2025-04", "net": 1580.43, "debt": 275.0, "spend": 3977.18, "income": 5832.61, "net_real": 1659.34, "debt_real": 288.73, "spend_real": 4175.83, "income_real": 6123.9}, {"m": "2025-05", "net": 972.14, "debt": 275.0, "spend": 4173.98, "income": 5421.12, "net_real": 1019.67, "debt_real": 288.45, "spend_real": 4378.08, "income_real": 5686.2}, {"m": "2025-06", "net": 1488.71, "debt": 275.0, "spend": 3878.86, "income": 5642.57, "net_real": 1557.56, "debt_real": 287.72, "spend_real": 4058.2, "income_real": 5903.48}, {"m": "2025-07", "net": 1731.11, "debt": 275.0, "spend": 4043.76, "income": 6049.87, "net_real": 1807.04, "debt_real": 287.06, "spend_real": 4221.1, "income_real": 6315.2}, {"m": "2025-08", "net": 3595.64, "debt": 275.0, "spend": 3981.43, "income": 7852.07, "net_real": 3740.28, "debt_real": 286.06, "spend_real": 4141.65, "income_real": 8167.99}, {"m": "2025-09", "net": 1970.68, "debt": 275.0, "spend": 3861.9, "income": 6107.58, "net_real": 2043.93, "debt_real": 285.22, "spend_real": 4005.47, "income_real": 6334.62}, {"m": "2025-10", "net": 1487.58, "debt": 275.0, "spend": 4179.04, "income": 5941.62, "net_real": 1540.94, "debt_real": 284.86, "spend_real": 4328.93, "income_real": 6154.73}, {"m": "2025-11", "net": 1347.87, "debt": 275.0, "spend": 4080.07, "income": 5702.94, "net_real": 1394.46, "debt_real": 284.5, "spend_real": 4221.08, "income_real": 5900.04}, {"m": "2025-12", "net": 508.82, "debt": 275.0, "spend": 4781.1, "income": 5564.92, "net_real": 524.82, "debt_real": 283.66, "spend_real": 4931.68, "income_real": 5740.16}, {"m": "2026-01", "net": 3748.04, "debt": 275.0, "spend": 4001.23, "income": 8024.27, "net_real": 3859.43, "debt_real": 283.18, "spend_real": 4120.22, "income_real": 8262.83}, {"m": "2026-02", "net": 1803.14, "debt": 275.0, "spend": 4171.46, "income": 6249.6, "net_real": 1851.81, "debt_real": 282.42, "spend_real": 4284.04, "income_real": 6418.27}, {"m": "2026-03", "net": 1477.95, "debt": 275.0, "spend": 4287.2, "income": 6040.15, "net_real": 1504.8, "debt_real": 280.0, "spend_real": 4365.15, "income_real": 6149.95}, {"m": "2026-04", "net": 1703.84, "debt": 275.0, "spend": 4155.22, "income": 6134.06, "net_real": 1723.79, "debt_real": 278.22, "spend_real": 4203.85, "income_real": 6205.86}, {"m": "2026-05", "net": 1543.87, "debt": 275.0, "spend": 4190.47, "income": 6009.34, "net_real": 1554.59, "debt_real": 276.91, "spend_real": 4219.56, "income_real": 6051.06}, {"m": "2026-06", "net": 1830.56, "debt": 275.0, "spend": 4054.85, "income": 6160.41, "net_real": 1851.13, "debt_real": 278.08, "spend_real": 4100.29, "income_real": 6229.5}]	2026-12-01 21:40:55.487375+00	18
people	[{"y": "2025", "who": "Rosie", "role": "earner", "amount": 49920.0}, {"y": "2025", "who": "Sam", "role": "earner", "amount": 23375.67}, {"y": "2026", "who": "Rosie", "role": "earner", "amount": 25480.0}, {"y": "2026", "who": "Sam", "role": "earner", "amount": 13137.83}, {"y": "2025", "who": "Household", "role": "payer", "amount": 49970.4}, {"y": "2025", "who": "Rosie", "role": "payer", "amount": 1420.07}, {"y": "2025", "who": "Sam", "role": "payer", "amount": 1295.16}, {"y": "2026", "who": "Household", "role": "payer", "amount": 25176.01}, {"y": "2026", "who": "Rosie", "role": "payer", "amount": 697.34}, {"y": "2026", "who": "Sam", "role": "payer", "amount": 637.08}]	2026-12-01 21:40:55.487375+00	10
reconciliation	[]	2026-12-01 21:40:55.487375+00	0
recurring	[{"item": "Car Insurance", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 2124.0, "monthly_now": 118.0}, {"item": "Electric", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 1902.4, "monthly_now": 106.19}, {"item": "Internet", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 1170.0, "monthly_now": 65.0}, {"item": "Water", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 855.53, "monthly_now": 47.45}, {"item": "Streaming", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 576.0, "monthly_now": 32.0}, {"item": "Renters Insurance", "last": "2026-06", "first": "2025-01", "active": true, "lifetime": 396.0, "monthly_now": 22.0}]	2026-12-01 21:40:55.487375+00	6
slush	[{"y": "2025", "item": "Emergency Fund", "amount": 3600.0}, {"y": "2025", "item": "Generosity", "amount": 4760.0}, {"y": "2025", "item": "Holiday", "amount": 280.0}, {"y": "2026", "item": "Emergency Fund", "amount": 1800.0}, {"y": "2026", "item": "Generosity", "amount": 2280.0}, {"y": "2026", "item": "Holiday", "amount": -95.0}]	2026-12-01 21:40:55.487375+00	6
verify	[]	2026-12-01 21:40:55.487375+00	0
yearly	[{"y": "2025", "net": 20610.04, "debt": 3300.0, "spend": 49385.63, "income": 73295.67, "months": 12, "net_real": 21530.08, "debt_real": 3444.71, "spend_real": 51544.75, "income_real": 76519.54, "savings_rate": 0.2812}, {"y": "2026", "net": 12107.4, "debt": 1650.0, "spend": 24860.43, "income": 38617.83, "months": 6, "net_real": 12345.55, "debt_real": 1678.81, "spend_real": 25293.11, "income_real": 39317.47, "savings_rate": 0.3135}]	2026-12-01 21:40:55.487375+00	2
review	[]	2026-12-01 21:40:55.487375+00	0
\.


--
-- Data for Name: goals; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.goals (key, value, unit, label, note, updated_at, confirmed_at) FROM stdin;
gross_annual	78000.0000	usd	Gross salary, annual	Invented for the sample household.	2026-12-01 21:40:55.385951+00	\N
pay_frequency	26.0000	paychecks/yr	Pay frequency	26 = every two weeks; two or three months carry three paychecks.	2026-12-01 21:40:55.385951+00	\N
giving_floor	0.0500	share of gross	Giving floor	Never below this share of gross.	2026-12-01 21:40:55.385951+00	\N
giving_target	0.0700	share of gross	Giving target	Work toward this share of gross.	2026-12-01 21:40:55.385951+00	\N
joy_target	0.0400	share of gross	Savings target	Share of gross planned into the Savings group.	2026-12-01 21:40:55.385951+00	\N
housing_cap	0.3500	share of take-home	Housing cap	Housing and utilities over net paychecks.	2026-12-01 21:40:55.385951+00	\N
investing_per_paycheck	150.0000	usd	Investing per paycheck	Deposited outside the budget app; not in the exports.	2026-12-01 21:40:55.385951+00	\N
\.


--
-- Data for Name: item_mapping; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.item_mapping (item, canonical_item, category, flow, note, updated_at) FROM stdin;
Rosie Paycheck	Paycheck	Income	income	Rosie, paid every two weeks	2026-12-01 21:40:55.385951+00
Sam Contract Income	Contract Income	Income	income	Sam, garden contracts	2026-12-01 21:40:55.385951+00
Charity	Generosity	Giving	expense		2026-12-01 21:40:55.385951+00
Emergency Fund	Emergency Fund	Savings	expense		2026-12-01 21:40:55.385951+00
Holiday	Holiday	Savings	expense		2026-12-01 21:40:55.385951+00
Rent	Rent	Housing	expense		2026-12-01 21:40:55.385951+00
Electric	Electric	Utilities	expense		2026-12-01 21:40:55.385951+00
Water	Water	Utilities	expense		2026-12-01 21:40:55.385951+00
Internet	Internet	Utilities	expense		2026-12-01 21:40:55.385951+00
Renters Insurance	Renters Insurance	Insurance	expense		2026-12-01 21:40:55.385951+00
Car Insurance	Car Insurance	Insurance	expense		2026-12-01 21:40:55.385951+00
Groceries	Groceries	Food	expense		2026-12-01 21:40:55.385951+00
Eating Out	Eating Out	Food	expense		2026-12-01 21:40:55.385951+00
Fuel	Fuel	Transportation	expense		2026-12-01 21:40:55.385951+00
Car Maintenance	Car Maintenance	Transportation	expense		2026-12-01 21:40:55.385951+00
Medicine	Medicine	Health	expense		2026-12-01 21:40:55.385951+00
Streaming	Streaming	Subscriptions	expense		2026-12-01 21:40:55.385951+00
Household Supplies	Household Supplies	Household	expense		2026-12-01 21:40:55.385951+00
Rosie Fun Money	Rosie Fun Money	Personal	expense		2026-12-01 21:40:55.385951+00
Sam Fun Money	Sam Fun Money	Personal	expense		2026-12-01 21:40:55.385951+00
Date Night	Eating Out	Fun	expense	counted with eating out	2026-12-01 21:40:55.385951+00
Student Loan	Student Loan	Debt	debt		2026-12-01 21:40:55.385951+00
Venmo Pass-Through	Venmo Pass-Through	Other	exclude	money moved for friends, not part of the household budget	2026-12-01 21:40:55.385951+00
\.


--
-- Data for Name: ledger; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.ledger (budget_month, calendar_month, date, grp, item, type, canonical_item, category, flow, merchant, merchant_norm, amount, amount_real, earner, payer, employer, is_transfer, is_plug, transfer_pair, in_totals, has_note, note, source_file, source_row) FROM stdin;
2025-01	2025-01	2025-01-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1528.81		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	2
2025-01	2025-01	2025-01-02	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-44.74	-47.17		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	3
2025-01	2025-01	2025-01-02	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-26.57	-28.01		Rosie		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	4
2025-01	2025-01	2025-01-03	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1982.19	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2025-EveryDollar-Transactions.csv	5
2025-01	2025-01	2025-01-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-316.31		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	6
2025-01	2025-01	2025-01-04	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-48.16	-50.78		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	7
2025-01	2025-01	2025-01-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-400.65		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	8
2025-01	2025-01	2025-01-05	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-84.77	-89.38		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	9
2025-01	2025-01	2025-01-05	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-24.58	-25.92		Sam		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	10
2025-01	2025-01	2025-01-06	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-27.87	-29.38		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	11
2025-01	2025-01	2025-01-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.53		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	12
2025-01	2025-01	2025-01-07	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-60.71	-64.01		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	13
2025-01	2025-01	2025-01-07	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1836.48	1936.30	Sam			f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	14
2025-01	2025-01	2025-01-07	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-24.90	-26.25		Sam		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	15
2025-01	2025-01	2025-01-08	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-25.10	-26.46		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	16
2025-01	2025-01	2025-01-08	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-40.50	-42.70		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	17
2025-01	2025-01	2025-01-09	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-18.26	-19.25		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	18
2025-01	2025-01	2025-01-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.20		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	19
2025-01	2025-01	2025-01-10	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-106.15	-111.92		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	20
2025-01	2025-01	2025-01-10	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-48.35	-50.98		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	21
2025-01	2025-01	2025-01-10	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-37.43	-39.46		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	22
2025-01	2025-01	2025-01-10	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-26.47	-27.91		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	23
2025-01	2025-01	2025-01-10	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-89.35	-94.21		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	24
2025-01	2025-01	2025-01-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-124.41		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	25
2025-01	2025-01	2025-01-12	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-36.91	-38.92		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	26
2025-01	2025-01	2025-01-12	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-50.40	-53.14		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	27
2025-01	2025-01	2025-01-14	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-35.71	-37.65		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	28
2025-01	2025-01	2025-01-15	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-104.25	-109.92		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	29
2025-01	2025-01	2025-01-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-289.95		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	30
2025-01	2025-01	2025-01-16	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-111.12	-117.16		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	31
2025-01	2025-01	2025-01-17	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1982.19	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2025-EveryDollar-Transactions.csv	32
2025-01	2025-01	2025-01-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-121.29	-127.88		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	33
2025-01	2025-01	2025-01-19	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-56.13	-59.18		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	34
2025-01	2025-01	2025-01-20	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-34.24	-36.10		Sam		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	35
2025-01	2025-01	2025-01-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-47.48	-50.06		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	36
2025-01	2025-01	2025-01-22	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-41.07	-43.30		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	37
2025-01	2025-01	2025-01-22	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-35.03	-36.93		Rosie		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	38
2025-01	2025-01	2025-01-23	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-46.50	-49.03		Rosie		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	39
2025-01	2025-01	2025-01-23	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-31.47	-33.18		Sam		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	40
2025-01	2025-01	2025-01-25	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-114.56	-120.79		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	41
2025-01	2025-01	2025-01-25	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-78.03	-82.27		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	42
2025-01	2025-01	2025-01-25	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-14.72	-15.52		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	43
2025-01	2025-01	2025-01-26	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-27.06	-28.53		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	44
2025-01	2025-01	2025-01-26	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-17.28	-18.22		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	45
2025-01	2025-01	2025-01-28	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-88.21	-93.00		Household		f	f	\N	t	f		db-01-2025-EveryDollar-Transactions.csv	46
2025-01	2025-01	2025-01-31	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1982.19	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2025-EveryDollar-Transactions.csv	47
2026-01	2026-01	2026-01-01	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-240.58	-247.73		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	2
2026-01	2026-01	2026-01-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1570.34		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	3
2026-01	2026-01	2026-01-02	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2018.27	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2026-EveryDollar-Transactions.csv	4
2026-01	2026-01	2026-01-03	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-29.91	-30.80		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	5
2026-01	2026-01	2026-01-03	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-31.89	-32.84		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	6
2026-01	2026-01	2026-01-03	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-33.04	-34.02		Rosie		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	7
2026-01	2026-01	2026-01-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-308.92		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	8
2026-01	2026-01	2026-01-04	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-83.08	-85.55		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	9
2026-01	2026-01	2026-01-05	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1020.53	1050.87	Sam			f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	10
2026-01	2026-01	2026-01-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-66.93		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	12
2026-01	2026-01	2026-01-07	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-139.42	-143.57		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	13
2026-01	2026-01	2026-01-08	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-84.94	-87.47		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	14
2026-01	2026-01	2026-01-08	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-81.12	-83.53		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	15
2026-01	2026-01	2026-01-08	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-31.38	-32.31		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	16
2026-01	2026-01	2026-01-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.65		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	17
2026-01	2026-01	2026-01-09	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-18.95	-19.51		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	18
2026-01	2026-01	2026-01-10	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-42.94	-44.22		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	19
2026-01	2026-01	2026-01-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-121.51		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	20
2026-01	2026-01	2026-01-12	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-21.88	-22.53		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	21
2026-01	2026-01	2026-01-13	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-39.88	-41.07		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	22
2026-01	2026-01	2026-01-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-283.18		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	23
2026-01	2026-01	2026-01-16	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-34.37	-35.39		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	24
2026-01	2026-01	2026-01-16	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2018.27	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2026-EveryDollar-Transactions.csv	25
2026-01	2026-01	2026-01-16	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-13.05	-13.44		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	26
2026-01	2026-01	2026-01-18	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-28.12	-28.96		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	27
2026-01	2026-01	2026-01-18	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-27.60	-28.42		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	28
2026-01	2026-01	2026-01-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-117.71	-121.21		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	29
2026-01	2026-01	2026-01-18	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-77.30	-79.60		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	30
2026-01	2026-01	2026-01-19	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-44.78	-46.11		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	31
2026-01	2026-01	2026-01-19	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-31.60	-32.54		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	32
2026-01	2026-01	2026-01-19	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-39.59	-40.77		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	33
2026-01	2026-01	2026-01-19	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-39.67	-40.85		Rosie		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	34
2026-01	2026-01	2026-01-19	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-65.51	-67.46		Sam		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	35
2026-01	2026-01	2026-01-20	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-83.98	-86.48		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	36
2026-01	2026-01	2026-01-20	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-80.16	-82.54		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	37
2026-01	2026-01	2026-01-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-43.61	-44.91		Rosie		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	38
2026-01	2026-01	2026-01-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-46.43	-47.81		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	39
2026-01	2026-01	2026-01-23	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-28.80	-29.66		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	40
2026-01	2026-01	2026-01-23	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-56.45	-58.13		Sam		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	41
2026-01	2026-01	2026-01-24	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-90.66	-93.36		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	42
2026-01	2026-01	2026-01-26	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-25.55	-26.31		Rosie		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	44
2026-01	2026-01	2026-01-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-30.46	-31.37		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	45
2026-01	2026-01	2026-01-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-58.21	-59.94		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	46
2026-01	2026-01	2026-01-27	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	1123.74	1157.15	Sam			f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	47
2026-01	2026-01	2026-01-28	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-28.61	-29.46		Household		f	f	\N	t	f		db-01-2026-EveryDollar-Transactions.csv	48
2026-01	2026-01	2026-01-30	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2018.27	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-01-2026-EveryDollar-Transactions.csv	49
2025-02	2025-02	2025-02-01	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-77.15	-81.16		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	2
2025-02	2025-02	2025-02-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1525.38		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	3
2025-02	2025-02	2025-02-03	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-69.16	-72.76		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	4
2025-02	2025-02	2025-02-03	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-40.13	-42.22		Sam		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	5
2025-02	2025-02	2025-02-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-315.60		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	6
2025-02	2025-02	2025-02-04	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-32.01	-33.67		Sam		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	7
2025-02	2025-02	2025-02-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-399.75		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	8
2025-02	2025-02	2025-02-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.38		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	9
2025-02	2025-02	2025-02-06	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-20.74	-21.82		Sam		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	10
2025-02	2025-02	2025-02-07	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-55.86	-58.76		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	11
2025-02	2025-02	2025-02-08	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-82.47	-86.76		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	12
2025-02	2025-02	2025-02-08	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-81.64	-85.88		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	13
2025-02	2025-02	2025-02-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-27.83	-29.28		Rosie		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	14
2025-02	2025-02	2025-02-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-26.57	-27.95		Rosie		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	15
2025-02	2025-02	2025-02-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.14		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	16
2025-02	2025-02	2025-02-10	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-48.74	-51.27		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	17
2025-02	2025-02	2025-02-10	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-39.92	-42.00		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	18
2025-02	2025-02	2025-02-10	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-68.97	-72.56		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	19
2025-02	2025-02	2025-02-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-63.84	-67.16		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	20
2025-02	2025-02	2025-02-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-124.13		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	21
2025-02	2025-02	2025-02-12	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-158.77	-167.02		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	22
2025-02	2025-02	2025-02-14	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1977.73	Rosie		Hobbiton Mill	f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	23
2025-02	2025-02	2025-02-14	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-40.59	-42.70		Sam		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	24
2025-02	2025-02	2025-02-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-289.30		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	25
2025-02	2025-02	2025-02-16	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-17.02	-17.90		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	26
2025-02	2025-02	2025-02-17	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-17.74	-18.66		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	27
2025-02	2025-02	2025-02-17	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-59.41	-62.50		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	28
2025-02	2025-02	2025-02-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-113.92	-119.84		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	29
2025-02	2025-02	2025-02-20	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-50.82	-53.46		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	30
2025-02	2025-02	2025-02-20	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-78.03	-82.09		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	31
2025-02	2025-02	2025-02-21	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-25.62	-26.95		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	32
2025-02	2025-02	2025-02-21	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-24.51	-25.78		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	33
2025-02	2025-02	2025-02-21	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-39.90	-41.97		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	34
2025-02	2025-02	2025-02-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-48.11	-50.61		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	35
2025-02	2025-02	2025-02-23	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-71.83	-75.56		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	36
2025-02	2025-02	2025-02-24	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-64.73	-68.10		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	37
2025-02	2025-02	2025-02-24	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-23.19	-24.40		Rosie		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	38
2025-02	2025-02	2025-02-24	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-14.98	-15.76		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	39
2025-02	2025-02	2025-02-26	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-28.16	-29.62		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	40
2025-02	2025-02	2025-02-27	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-41.02	-43.15		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	41
2025-02	2025-02	2025-02-27	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-54.67	-57.51		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	42
2025-02	2025-02	2025-02-27	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-23.21	-24.42		Rosie		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	43
2025-02	2025-02	2025-02-28	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-24.50	-25.77		Household		f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	44
2025-02	2025-02	2025-02-28	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1977.73	Rosie		Hobbiton Mill	f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	45
2025-02	2025-02	2025-02-28	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	2268.04	2385.95	Sam			f	f	\N	t	f		db-02-2025-EveryDollar-Transactions.csv	46
2026-02	2026-02	2026-02-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1566.16		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	2
2026-02	2026-02	2026-02-01	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	531.87	546.22	Sam			f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	3
2026-02	2026-02	2026-02-01	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-13.03	-13.38		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	4
2026-02	2026-02	2026-02-02	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-140.33	-144.12		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	5
2026-02	2026-02	2026-02-02	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-102.06	-104.81		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	6
2026-02	2026-02	2026-02-02	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-18.97	-19.48		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	7
2026-02	2026-02	2026-02-03	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-33.95	-34.87		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	8
2026-02	2026-02	2026-02-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-308.10		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	9
2026-02	2026-02	2026-02-04	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-21.75	-22.34		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	10
2026-02	2026-02	2026-02-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-390.26		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	11
2026-02	2026-02	2026-02-05	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-46.12	-47.36		Rosie		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	12
2026-02	2026-02	2026-02-05	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	840.37	863.05	Sam			f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	13
2026-02	2026-02	2026-02-05	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-19.72	-20.25		Sam		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	14
2026-02	2026-02	2026-02-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-66.75		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	15
2026-02	2026-02	2026-02-08	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-25.26	-25.94		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	17
2026-02	2026-02	2026-02-09	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-121.91	-125.20		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	18
2026-02	2026-02	2026-02-09	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-58.12	-59.69		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	19
2026-02	2026-02	2026-02-09	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-46.07	-47.31		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	20
2026-02	2026-02	2026-02-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.59		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	21
2026-02	2026-02	2026-02-09	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-55.24	-56.73		Rosie		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	22
2026-02	2026-02	2026-02-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-121.18		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	23
2026-02	2026-02	2026-02-13	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2012.90	Rosie		Hobbiton Mill	f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	24
2026-02	2026-02	2026-02-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-282.42		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	26
2026-02	2026-02	2026-02-17	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-30.22	-31.04		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	27
2026-02	2026-02	2026-02-17	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-85.08	-87.38		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	28
2026-02	2026-02	2026-02-17	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-69.46	-71.33		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	29
2026-02	2026-02	2026-02-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-113.72	-116.79		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	30
2026-02	2026-02	2026-02-18	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-30.24	-31.06		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	31
2026-02	2026-02	2026-02-18	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-48.32	-49.62		Sam		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	32
2026-02	2026-02	2026-02-19	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-20.97	-21.54		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	33
2026-02	2026-02	2026-02-19	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-30.56	-31.38		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	34
2026-02	2026-02	2026-02-19	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-141.75	-145.58		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	35
2026-02	2026-02	2026-02-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Transfer to Holiday	Transfer To Holiday	-45.00	-46.21		Household		f	f	\N	t	t	covered the toy fund	db-02-2026-EveryDollar-Transactions.csv	36
2026-02	2026-02	2026-02-20	Savings	Holiday	Expense	Holiday	Savings	expense	Transfer from Date Night	Transfer From Date Night	45.00	46.21		Household		f	f	\N	t	t	covered the toy fund	db-02-2026-EveryDollar-Transactions.csv	37
2026-02	2026-02	2026-02-20	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-50.56	-51.92		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	38
2026-02	2026-02	2026-02-21	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-28.39	-29.16		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	39
2026-02	2026-02	2026-02-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-52.17	-53.58		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	40
2026-02	2026-02	2026-02-22	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-122.17	-125.47		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	41
2026-02	2026-02	2026-02-22	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-30.17	-30.98		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	42
2026-02	2026-02	2026-02-23	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-27.68	-28.43		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	43
2026-02	2026-02	2026-02-24	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-80.80	-82.98		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	44
2026-02	2026-02	2026-02-25	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-17.74	-18.22		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	45
2026-02	2026-02	2026-02-25	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	957.36	983.20	Sam			f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	46
2026-02	2026-02	2026-02-27	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-34.07	-34.99		Household		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	47
2026-02	2026-02	2026-02-27	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2012.90	Rosie		Hobbiton Mill	f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	48
2026-02	2026-02	2026-02-28	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-44.86	-46.07		Sam		f	f	\N	t	f		db-02-2026-EveryDollar-Transactions.csv	49
2025-03	2025-03	2025-03-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1524.87		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	2
2025-03	2025-03	2025-03-01	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-27.27	-28.68		Rosie		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	3
2025-03	2025-03	2025-03-02	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-17.68	-18.59		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	4
2025-03	2025-03	2025-03-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-315.49		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	5
2025-03	2025-03	2025-03-04	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-56.00	-58.89		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	6
2025-03	2025-03	2025-03-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-399.62		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	7
2025-03	2025-03	2025-03-05	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-117.22	-123.27		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	8
2025-03	2025-03	2025-03-05	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-113.35	-119.20		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	9
2025-03	2025-03	2025-03-05	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-58.50	-61.52		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	10
2025-03	2025-03	2025-03-06	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-113.31	-119.16		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	11
2025-03	2025-03	2025-03-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.36		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	12
2025-03	2025-03	2025-03-08	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-130.24	-136.97		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	13
2025-03	2025-03	2025-03-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.14		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	14
2025-03	2025-03	2025-03-10	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-35.71	-37.55		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	15
2025-03	2025-03	2025-03-10	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-103.64	-108.99		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	16
2025-03	2025-03	2025-03-10	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1915.85	2014.78	Sam			f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	17
2025-03	2025-03	2025-03-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-59.91	-63.00		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	18
2025-03	2025-03	2025-03-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-124.09		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	19
2025-03	2025-03	2025-03-12	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-66.95	-70.41		Sam		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	20
2025-03	2025-03	2025-03-13	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-14.32	-15.06		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	21
2025-03	2025-03	2025-03-14	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-31.18	-32.79		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	22
2025-03	2025-03	2025-03-14	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1977.08	Rosie		Hobbiton Mill	f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	23
2025-03	2025-03	2025-03-15	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-46.76	-49.17		Rosie		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	24
2025-03	2025-03	2025-03-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-289.20		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	25
2025-03	2025-03	2025-03-17	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-56.00	-58.89		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	26
2025-03	2025-03	2025-03-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-100.40	-105.58		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	28
2025-03	2025-03	2025-03-18	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-67.72	-71.22		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	29
2025-03	2025-03	2025-03-19	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-22.01	-23.15		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	30
2025-03	2025-03	2025-03-19	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-19.74	-20.76		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	31
2025-03	2025-03	2025-03-19	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-63.59	-66.87		Sam		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	32
2025-03	2025-03	2025-03-20	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-40.36	-42.44		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	33
2025-03	2025-03	2025-03-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-43.14	-45.37		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	34
2025-03	2025-03	2025-03-22	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-29.83	-31.37		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	35
2025-03	2025-03	2025-03-23	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-22.93	-24.11		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	36
2025-03	2025-03	2025-03-23	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-97.68	-102.72		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	37
2025-03	2025-03	2025-03-24	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-31.93	-33.58		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	38
2025-03	2025-03	2025-03-26	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-136.64	-143.70		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	39
2025-03	2025-03	2025-03-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-39.91	-41.97		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	40
2025-03	2025-03	2025-03-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-26.50	-27.87		Household		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	41
2025-03	2025-03	2025-03-27	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-51.76	-54.43		Rosie		f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	42
2025-03	2025-03	2025-03-28	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1977.08	Rosie		Hobbiton Mill	f	f	\N	t	f		db-03-2025-EveryDollar-Transactions.csv	43
2026-03	2026-03	2026-03-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1552.73		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	2
2026-03	2026-03	2026-03-03	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1445.55	1471.83	Sam			f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	3
2026-03	2026-03	2026-03-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-305.45		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	4
2026-03	2026-03	2026-03-04	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-54.97	-55.97		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	5
2026-03	2026-03	2026-03-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-386.91		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	7
2026-03	2026-03	2026-03-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-66.18		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	8
2026-03	2026-03	2026-03-06	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-57.86	-58.91		Rosie		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	9
2026-03	2026-03	2026-03-09	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-58.62	-59.69		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	10
2026-03	2026-03	2026-03-09	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-49.60	-50.50		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	11
2026-03	2026-03	2026-03-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.40		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	12
2026-03	2026-03	2026-03-09	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	674.60	686.86	Sam			f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	13
2026-03	2026-03	2026-03-10	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-14.86	-15.13		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	14
2026-03	2026-03	2026-03-11	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-35.23	-35.87		Rosie		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	15
2026-03	2026-03	2026-03-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-120.15		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	16
2026-03	2026-03	2026-03-12	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-38.26	-38.96		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	17
2026-03	2026-03	2026-03-13	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-76.65	-78.04		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	18
2026-03	2026-03	2026-03-13	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-45.36	-46.18		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	19
2026-03	2026-03	2026-03-13	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1995.63	Rosie		Hobbiton Mill	f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	20
2026-03	2026-03	2026-03-13	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-36.04	-36.70		Sam		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	21
2026-03	2026-03	2026-03-15	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-159.52	-162.42		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	22
2026-03	2026-03	2026-03-15	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-63.19	-64.34		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	23
2026-03	2026-03	2026-03-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-280.00		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	24
2026-03	2026-03	2026-03-16	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-81.38	-82.86		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	25
2026-03	2026-03	2026-03-17	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-52.66	-53.62		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	26
2026-03	2026-03	2026-03-17	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-49.05	-49.94		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	27
2026-03	2026-03	2026-03-17	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-69.32	-70.58		Sam		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	28
2026-03	2026-03	2026-03-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-89.02	-90.64		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	30
2026-03	2026-03	2026-03-18	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-93.82	-95.53		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	31
2026-03	2026-03	2026-03-19	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-69.89	-71.16		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	32
2026-03	2026-03	2026-03-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-116.19	-118.30		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	33
2026-03	2026-03	2026-03-20	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-85.21	-86.76		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	34
2026-03	2026-03	2026-03-20	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-17.14	-17.45		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	35
2026-03	2026-03	2026-03-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-47.00	-47.85		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	36
2026-03	2026-03	2026-03-24	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-42.12	-42.89		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	37
2026-03	2026-03	2026-03-24	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-39.25	-39.96		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	38
2026-03	2026-03	2026-03-25	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-25.09	-25.55		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	39
2026-03	2026-03	2026-03-26	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-54.44	-55.43		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	40
2026-03	2026-03	2026-03-26	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-44.99	-45.81		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	41
2026-03	2026-03	2026-03-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-90.95	-92.60		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	42
2026-03	2026-03	2026-03-27	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1995.63	Rosie		Hobbiton Mill	f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	43
2026-03	2026-03	2026-03-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-35.27	-35.91		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	44
2026-03	2026-03	2026-03-28	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-84.25	-85.78		Household		f	f	\N	t	f		db-03-2026-EveryDollar-Transactions.csv	45
2025-04	2025-04	2025-04-01	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-25.43	-26.70		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	2
2025-04	2025-04	2025-04-01	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-15.70	-16.48		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	3
2025-04	2025-04	2025-04-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1522.41		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	4
2025-04	2025-04	2025-04-01	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-41.86	-43.95		Rosie		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	5
2025-04	2025-04	2025-04-03	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-70.08	-73.58		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	6
2025-04	2025-04	2025-04-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-314.98		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	7
2025-04	2025-04	2025-04-05	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-31.79	-33.38		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	8
2025-04	2025-04	2025-04-05	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-50.18	-52.69		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	9
2025-04	2025-04	2025-04-05	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-24.34	-25.56		Sam		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	10
2025-04	2025-04	2025-04-06	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-79.22	-83.18		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	11
2025-04	2025-04	2025-04-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.25		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	12
2025-04	2025-04	2025-04-07	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-17.57	-18.45		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	14
2025-04	2025-04	2025-04-07	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-77.23	-81.09		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	15
2025-04	2025-04	2025-04-08	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-43.36	-45.53		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	16
2025-04	2025-04	2025-04-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.10		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	17
2025-04	2025-04	2025-04-09	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-39.73	-41.71		Rosie		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	18
2025-04	2025-04	2025-04-09	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-20.99	-22.04		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	19
2025-04	2025-04	2025-04-10	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-34.80	-36.54		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	20
2025-04	2025-04	2025-04-11	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-14.96	-15.71		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	21
2025-04	2025-04	2025-04-11	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1973.89	Rosie		Hobbiton Mill	f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	22
2025-04	2025-04	2025-04-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-123.89		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	23
2025-04	2025-04	2025-04-13	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-46.72	-49.05		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	24
2025-04	2025-04	2025-04-14	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-186.81	-196.14		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	25
2025-04	2025-04	2025-04-14	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-26.34	-27.66		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	26
2025-04	2025-04	2025-04-14	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-11.01	-11.56		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	27
2025-04	2025-04	2025-04-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-288.73		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	28
2025-04	2025-04	2025-04-16	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-28.24	-29.65		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	29
2025-04	2025-04	2025-04-17	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-19.45	-20.42		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	30
2025-04	2025-04	2025-04-17	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-83.28	-87.44		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	31
2025-04	2025-04	2025-04-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-92.71	-97.34		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	32
2025-04	2025-04	2025-04-18	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-63.99	-67.19		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	33
2025-04	2025-04	2025-04-19	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	2072.61	2176.12	Sam			f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	34
2025-04	2025-04	2025-04-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-50.56	-53.08		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	36
2025-04	2025-04	2025-04-23	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-86.33	-90.64		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	37
2025-04	2025-04	2025-04-23	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-21.43	-22.50		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	38
2025-04	2025-04	2025-04-24	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-193.19	-202.84		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	39
2025-04	2025-04	2025-04-25	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-71.10	-74.65		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	40
2025-04	2025-04	2025-04-25	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1973.89	Rosie		Hobbiton Mill	f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	41
2025-04	2025-04	2025-04-25	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-27.45	-28.82		Sam		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	42
2025-04	2025-04	2025-04-26	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-63.99	-67.19		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	43
2025-04	2025-04	2025-04-26	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-51.80	-54.39		Rosie		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	44
2025-04	2025-04	2025-04-27	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-169.96	-178.45		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	45
2025-04	2025-04	2025-04-27	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-47.17	-49.53		Sam		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	46
2025-04	2025-04	2025-04-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-40.58	-42.61		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	47
2025-04	2025-04	2025-04-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-25.90	-27.19		Household		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	48
2025-04	2025-04	2025-04-28	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-26.93	-28.27		Sam		f	f	\N	t	f		db-04-2025-EveryDollar-Transactions.csv	49
2026-04	2026-04	2026-04-01	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-243.20	-246.05		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	2
2026-04	2026-04	2026-04-01	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-27.42	-27.74		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	3
2026-04	2026-04	2026-04-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1542.85		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	4
2026-04	2026-04	2026-04-01	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-21.41	-21.66		Rosie		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	5
2026-04	2026-04	2026-04-02	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-89.27	-90.31		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	6
2026-04	2026-04	2026-04-03	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-19.73	-19.96		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	7
2026-04	2026-04	2026-04-03	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-16.88	-17.08		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	8
2026-04	2026-04	2026-04-03	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-32.23	-32.61		Sam		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	9
2026-04	2026-04	2026-04-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-303.51		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	10
2026-04	2026-04	2026-04-05	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-77.00	-77.90		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	11
2026-04	2026-04	2026-04-05	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-33.94	-34.34		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	12
2026-04	2026-04	2026-04-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-65.76		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	14
2026-04	2026-04	2026-04-07	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-107.17	-108.42		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	15
2026-04	2026-04	2026-04-08	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-30.82	-31.18		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	16
2026-04	2026-04	2026-04-08	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	741.61	750.29	Sam			f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	17
2026-04	2026-04	2026-04-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.26		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	19
2026-04	2026-04	2026-04-09	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-38.03	-38.48		Rosie		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	20
2026-04	2026-04	2026-04-10	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-47.28	-47.83		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	21
2026-04	2026-04	2026-04-10	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1982.94	Rosie		Hobbiton Mill	f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	22
2026-04	2026-04	2026-04-11	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-117.68	-119.06		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	23
2026-04	2026-04	2026-04-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-119.38		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	24
2026-04	2026-04	2026-04-12	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-27.21	-27.53		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	25
2026-04	2026-04	2026-04-14	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-70.30	-71.12		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	26
2026-04	2026-04	2026-04-15	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-107.13	-108.38		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	27
2026-04	2026-04	2026-04-15	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-24.27	-24.55		Sam		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	28
2026-04	2026-04	2026-04-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-278.22		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	29
2026-04	2026-04	2026-04-16	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-54.68	-55.32		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	30
2026-04	2026-04	2026-04-16	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-71.68	-72.52		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	31
2026-04	2026-04	2026-04-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-100.41	-101.59		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	32
2026-04	2026-04	2026-04-18	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-10.58	-10.70		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	33
2026-04	2026-04	2026-04-19	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-136.80	-138.40		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	34
2026-04	2026-04	2026-04-19	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-84.81	-85.80		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	35
2026-04	2026-04	2026-04-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-90.56	-91.62		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	36
2026-04	2026-04	2026-04-20	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	752.35	761.16	Sam			f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	37
2026-04	2026-04	2026-04-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-24.46	-24.75		Rosie		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	38
2026-04	2026-04	2026-04-21	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-39.80	-40.27		Sam		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	39
2026-04	2026-04	2026-04-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-47.29	-47.84		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	40
2026-04	2026-04	2026-04-22	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	720.10	728.53	Sam			f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	41
2026-04	2026-04	2026-04-23	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-23.76	-24.04		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	42
2026-04	2026-04	2026-04-24	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-20.65	-20.89		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	43
2026-04	2026-04	2026-04-24	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-61.37	-62.09		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	44
2026-04	2026-04	2026-04-24	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1982.94	Rosie		Hobbiton Mill	f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	45
2026-04	2026-04	2026-04-25	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-25.64	-25.94		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	46
2026-04	2026-04	2026-04-25	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-21.42	-21.67		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	47
2026-04	2026-04	2026-04-26	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-12.51	-12.66		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	48
2026-04	2026-04	2026-04-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-27.76	-28.08		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	49
2026-04	2026-04	2026-04-27	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-91.50	-92.57		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	50
2026-04	2026-04	2026-04-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-16.24	-16.43		Household		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	51
2026-04	2026-04	2026-04-28	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-32.33	-32.71		Rosie		f	f	\N	t	f		db-04-2026-EveryDollar-Transactions.csv	52
2025-05	2025-05	2025-05-01	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-68.84	-72.21		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	2
2025-05	2025-05	2025-05-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1520.90		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	3
2025-05	2025-05	2025-05-02	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-41.41	-43.43		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	4
2025-05	2025-05	2025-05-03	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-76.32	-80.05		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	5
2025-05	2025-05	2025-05-03	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-21.40	-22.45		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	6
2025-05	2025-05	2025-05-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-314.67		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	7
2025-05	2025-05	2025-05-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-398.58		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	8
2025-05	2025-05	2025-05-06	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-26.32	-27.61		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	9
2025-05	2025-05	2025-05-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.18		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	10
2025-05	2025-05	2025-05-07	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-53.44	-56.05		Rosie		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	11
2025-05	2025-05	2025-05-07	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-13.07	-13.71		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	12
2025-05	2025-05	2025-05-08	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-118.22	-124.00		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	13
2025-05	2025-05	2025-05-08	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-31.02	-32.54		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	14
2025-05	2025-05	2025-05-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-42.18	-44.24		Rosie		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	15
2025-05	2025-05	2025-05-08	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	688.96	722.65	Sam			f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	16
2025-05	2025-05	2025-05-09	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-25.84	-27.10		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	17
2025-05	2025-05	2025-05-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.08		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	18
2025-05	2025-05	2025-05-09	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1971.93	Rosie		Hobbiton Mill	f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	19
2025-05	2025-05	2025-05-10	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-70.31	-73.75		Sam		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	20
2025-05	2025-05	2025-05-11	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-34.61	-36.30		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	21
2025-05	2025-05	2025-05-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-101.76	-106.74		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	22
2025-05	2025-05	2025-05-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-70.33	-73.77		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	23
2025-05	2025-05	2025-05-11	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	413.36	433.57	Sam			f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	24
2025-05	2025-05	2025-05-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-123.77		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	25
2025-05	2025-05	2025-05-13	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-64.35	-67.50		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	26
2025-05	2025-05	2025-05-13	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-25.15	-26.38		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	27
2025-05	2025-05	2025-05-15	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-100.74	-105.67		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	28
2025-05	2025-05	2025-05-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-288.45		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	29
2025-05	2025-05	2025-05-16	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-67.34	-70.63		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	30
2025-05	2025-05	2025-05-16	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-18.93	-19.86		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	31
2025-05	2025-05	2025-05-17	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-59.72	-62.64		Sam		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	32
2025-05	2025-05	2025-05-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-111.51	-116.96		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	33
2025-05	2025-05	2025-05-18	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-15.53	-16.29		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	34
2025-05	2025-05	2025-05-18	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	558.80	586.12	Sam			f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	35
2025-05	2025-05	2025-05-19	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-32.81	-34.41		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	36
2025-05	2025-05	2025-05-19	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-25.24	-26.47		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	37
2025-05	2025-05	2025-05-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Transfer to Holiday	Transfer To Holiday	-40.00	-41.96		Household		f	f	\N	t	t	covered the toy fund	db-05-2025-EveryDollar-Transactions.csv	38
2025-05	2025-05	2025-05-20	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-29.59	-31.04		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	39
2025-05	2025-05	2025-05-20	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-85.30	-89.47		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	40
2025-05	2025-05	2025-05-20	Savings	Holiday	Expense	Holiday	Savings	expense	Transfer from Date Night	Transfer From Date Night	40.00	41.96		Household		f	f	\N	t	t	covered the toy fund	db-05-2025-EveryDollar-Transactions.csv	41
2025-05	2025-05	2025-05-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-44.86	-47.05		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	42
2025-05	2025-05	2025-05-22	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-66.23	-69.47		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	43
2025-05	2025-05	2025-05-23	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1971.93	Rosie		Hobbiton Mill	f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	44
2025-05	2025-05	2025-05-24	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-126.38	-132.56		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	45
2025-05	2025-05	2025-05-26	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-57.95	-60.78		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	46
2025-05	2025-05	2025-05-26	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-112.28	-117.77		Household		f	f	\N	t	f		db-05-2025-EveryDollar-Transactions.csv	47
2026-05	2026-05	2026-05-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1535.59		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	2
2026-05	2026-05	2026-05-01	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-36.44	-36.69		Rosie		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	3
2026-05	2026-05	2026-05-01	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	588.01	592.09	Sam			f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	4
2026-05	2026-05	2026-05-02	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-39.13	-39.40		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	5
2026-05	2026-05	2026-05-03	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-48.46	-48.80		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	6
2026-05	2026-05	2026-05-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-302.08		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	7
2026-05	2026-05	2026-05-04	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-80.68	-81.24		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	8
2026-05	2026-05	2026-05-05	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-38.29	-38.56		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	9
2026-05	2026-05	2026-05-05	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-45.02	-45.33		Rosie		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	10
2026-05	2026-05	2026-05-05	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-19.28	-19.41		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	11
2026-05	2026-05	2026-05-06	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-52.52	-52.88		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	12
2026-05	2026-05	2026-05-06	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-61.47	-61.90		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	13
2026-05	2026-05	2026-05-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-65.45		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	14
2026-05	2026-05	2026-05-07	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-200.44	-201.83		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	15
2026-05	2026-05	2026-05-08	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1973.61	Rosie		Hobbiton Mill	f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	16
2026-05	2026-05	2026-05-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.15		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	17
2026-05	2026-05	2026-05-10	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-33.66	-33.89		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	18
2026-05	2026-05	2026-05-10	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-12.72	-12.81		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	19
2026-05	2026-05	2026-05-11	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-37.07	-37.33		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	20
2026-05	2026-05	2026-05-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-118.82		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	21
2026-05	2026-05	2026-05-12	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-29.45	-29.65		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	22
2026-05	2026-05	2026-05-12	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-37.48	-37.74		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	23
2026-05	2026-05	2026-05-13	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-59.61	-60.02		Sam		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	24
2026-05	2026-05	2026-05-14	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-33.21	-33.44		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	25
2026-05	2026-05	2026-05-14	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-49.69	-50.04		Sam		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	26
2026-05	2026-05	2026-05-15	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-113.98	-114.77		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	27
2026-05	2026-05	2026-05-15	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-103.73	-104.45		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	28
2026-05	2026-05	2026-05-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-276.91		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	29
2026-05	2026-05	2026-05-16	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-114.03	-114.82		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	30
2026-05	2026-05	2026-05-17	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-57.63	-58.03		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	31
2026-05	2026-05	2026-05-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-91.93	-92.57		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	32
2026-05	2026-05	2026-05-18	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-69.15	-69.63		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	33
2026-05	2026-05	2026-05-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Transfer to Holiday	Transfer To Holiday	-50.00	-50.35		Household		f	f	\N	t	t	covered the toy fund	db-05-2026-EveryDollar-Transactions.csv	34
2026-05	2026-05	2026-05-20	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-55.07	-55.45		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	35
2026-05	2026-05	2026-05-20	Savings	Holiday	Expense	Holiday	Savings	expense	Transfer from Date Night	Transfer From Date Night	50.00	50.35		Household		f	f	\N	t	t	covered the toy fund	db-05-2026-EveryDollar-Transactions.csv	36
2026-05	2026-05	2026-05-20	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	600.54	604.71	Sam			f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	37
2026-05	2026-05	2026-05-21	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-67.34	-67.81		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	38
2026-05	2026-05	2026-05-21	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-37.87	-38.13		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	39
2026-05	2026-05	2026-05-21	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-43.93	-44.24		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	40
2026-05	2026-05	2026-05-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-44.30	-44.61		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	41
2026-05	2026-05	2026-05-22	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-179.56	-180.81		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	42
2026-05	2026-05	2026-05-22	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1973.61	Rosie		Hobbiton Mill	f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	43
2026-05	2026-05	2026-05-24	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-57.63	-58.03		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	44
2026-05	2026-05	2026-05-25	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-37.03	-37.29		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	45
2026-05	2026-05	2026-05-25	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-34.50	-34.74		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	46
2026-05	2026-05	2026-05-26	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-25.51	-25.69		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	47
2026-05	2026-05	2026-05-26	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-45.04	-45.35		Rosie		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	48
2026-05	2026-05	2026-05-27	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-22.72	-22.88		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	49
2026-05	2026-05	2026-05-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-44.90	-45.21		Household		f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	50
2026-05	2026-05	2026-05-28	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	900.79	907.04	Sam			f	f	\N	t	f		db-05-2026-EveryDollar-Transactions.csv	51
2025-06	2025-06	2025-06-01	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-41.49	-43.41		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	2
2025-06	2025-06	2025-06-01	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-80.27	-83.98		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	3
2025-06	2025-06	2025-06-01	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-14.34	-15.00		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	4
2025-06	2025-06	2025-06-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1517.05		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	5
2025-06	2025-06	2025-06-01	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	1216.43	1272.68	Sam			f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	6
2025-06	2025-06	2025-06-01	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-22.67	-23.72		Sam		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	7
2025-06	2025-06	2025-06-02	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-46.99	-49.16		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	8
2025-06	2025-06	2025-06-02	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-34.21	-35.79		Sam		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	9
2025-06	2025-06	2025-06-03	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-50.42	-52.75		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	10
2025-06	2025-06	2025-06-03	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-72.10	-75.43		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	11
2025-06	2025-06	2025-06-03	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-35.64	-37.29		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	12
2025-06	2025-06	2025-06-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-313.87		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	13
2025-06	2025-06	2025-06-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-397.57		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	14
2025-06	2025-06	2025-06-06	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-28.23	-29.54		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	15
2025-06	2025-06	2025-06-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-68.01		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	16
2025-06	2025-06	2025-06-06	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1966.93	Rosie		Hobbiton Mill	f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	17
2025-06	2025-06	2025-06-08	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-20.37	-21.31		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	18
2025-06	2025-06	2025-06-08	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-57.52	-60.18		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	19
2025-06	2025-06	2025-06-08	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-19.05	-19.93		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	20
2025-06	2025-06	2025-06-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-23.02		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	21
2025-06	2025-06	2025-06-09	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-12.95	-13.55		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	22
2025-06	2025-06	2025-06-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-123.46		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	23
2025-06	2025-06	2025-06-12	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-20.16	-21.09		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	24
2025-06	2025-06	2025-06-13	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-107.45	-112.42		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	25
2025-06	2025-06	2025-06-14	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-65.62	-68.65		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	27
2025-06	2025-06	2025-06-15	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-40.50	-42.37		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	28
2025-06	2025-06	2025-06-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-287.72		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	29
2025-06	2025-06	2025-06-16	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-42.37	-44.33		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	30
2025-06	2025-06	2025-06-16	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-39.69	-41.53		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	31
2025-06	2025-06	2025-06-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-88.25	-92.33		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	32
2025-06	2025-06	2025-06-18	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-43.75	-45.77		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	33
2025-06	2025-06	2025-06-20	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1880.00	1966.93	Rosie		Hobbiton Mill	f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	34
2025-06	2025-06	2025-06-20	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-37.00	-38.71		Sam		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	35
2025-06	2025-06	2025-06-21	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-43.36	-45.36		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	36
2025-06	2025-06	2025-06-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-64.83	-67.83		Rosie		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	37
2025-06	2025-06	2025-06-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-52.00	-54.40		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	38
2025-06	2025-06	2025-06-22	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-76.96	-80.52		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	39
2025-06	2025-06	2025-06-23	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-28.20	-29.50		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	40
2025-06	2025-06	2025-06-23	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-76.15	-79.67		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	41
2025-06	2025-06	2025-06-25	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-18.19	-19.03		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	43
2025-06	2025-06	2025-06-25	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-70.58	-73.84		Rosie		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	44
2025-06	2025-06	2025-06-26	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-22.21	-23.24		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	45
2025-06	2025-06	2025-06-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-35.54	-37.18		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	46
2025-06	2025-06	2025-06-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-17.77	-18.59		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	47
2025-06	2025-06	2025-06-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-17.03	-17.82		Household		f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	48
2025-06	2025-06	2025-06-28	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	666.14	696.94	Sam			f	f	\N	t	f		db-06-2025-EveryDollar-Transactions.csv	49
2026-06	2026-06	2026-06-01	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-19.14	-19.35		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	2
2026-06	2026-06	2026-06-01	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-18.08	-18.28		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	3
2026-06	2026-06	2026-06-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1542.10		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	4
2026-06	2026-06	2026-06-02	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-59.30	-59.97		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	5
2026-06	2026-06	2026-06-03	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-58.15	-58.80		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	6
2026-06	2026-06	2026-06-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-303.36		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	7
2026-06	2026-06	2026-06-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-384.26		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	8
2026-06	2026-06	2026-06-05	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1981.98	Rosie		Hobbiton Mill	f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	9
2026-06	2026-06	2026-06-05	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-20.85	-21.08		Sam		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	10
2026-06	2026-06	2026-06-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-65.73		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	11
2026-06	2026-06	2026-06-08	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-43.09	-43.57		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	12
2026-06	2026-06	2026-06-08	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-34.28	-34.66		Sam		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	13
2026-06	2026-06	2026-06-09	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-78.73	-79.61		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	14
2026-06	2026-06	2026-06-09	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-93.69	-94.74		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	15
2026-06	2026-06	2026-06-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.25		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	16
2026-06	2026-06	2026-06-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-119.32		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	17
2026-06	2026-06	2026-06-12	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-49.10	-49.65		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	18
2026-06	2026-06	2026-06-12	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-47.86	-48.40		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	19
2026-06	2026-06	2026-06-12	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-68.98	-69.75		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	20
2026-06	2026-06	2026-06-13	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-61.00	-61.68		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	21
2026-06	2026-06	2026-06-13	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-41.96	-42.43		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	22
2026-06	2026-06	2026-06-14	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-52.60	-53.19		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	23
2026-06	2026-06	2026-06-14	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-82.92	-83.85		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	24
2026-06	2026-06	2026-06-14	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	2240.41	2265.54	Sam			f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	25
2026-06	2026-06	2026-06-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-278.08		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	26
2026-06	2026-06	2026-06-16	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-24.98	-25.26		Rosie		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	27
2026-06	2026-06	2026-06-17	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-45.38	-45.89		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	28
2026-06	2026-06	2026-06-17	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-56.00	-56.63		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	29
2026-06	2026-06	2026-06-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-86.36	-87.33		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	30
2026-06	2026-06	2026-06-18	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-22.70	-22.95		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	31
2026-06	2026-06	2026-06-19	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-60.30	-60.98		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	32
2026-06	2026-06	2026-06-19	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	1981.98	Rosie		Hobbiton Mill	f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	33
2026-06	2026-06	2026-06-20	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-74.30	-75.13		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	34
2026-06	2026-06	2026-06-20	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-17.84	-18.04		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	35
2026-06	2026-06	2026-06-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-28.04	-28.35		Rosie		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	36
2026-06	2026-06	2026-06-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-25.00	-25.28		Rosie		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	37
2026-06	2026-06	2026-06-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-51.06	-51.63		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	38
2026-06	2026-06	2026-06-23	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-50.61	-51.18		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	39
2026-06	2026-06	2026-06-25	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-40.27	-40.72		Rosie		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	40
2026-06	2026-06	2026-06-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-93.69	-94.74		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	41
2026-06	2026-06	2026-06-27	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-88.30	-89.29		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	42
2026-06	2026-06	2026-06-27	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-14.16	-14.32		Household		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	43
2026-06	2026-06	2026-06-28	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-36.13	-36.54		Sam		f	f	\N	t	f		db-06-2026-EveryDollar-Transactions.csv	44
2025-07	2025-07	2025-07-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1513.59		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	2
2025-07	2025-07	2025-07-02	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-87.38	-91.21		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	3
2025-07	2025-07	2025-07-02	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-34.33	-35.84		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	4
2025-07	2025-07	2025-07-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-313.16		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	5
2025-07	2025-07	2025-07-04	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2045.96	Rosie		Hobbiton Mill	f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	6
2025-07	2025-07	2025-07-04	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-18.67	-19.49		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	7
2025-07	2025-07	2025-07-05	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-34.33	-35.84		Rosie		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	8
2025-07	2025-07	2025-07-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.85		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	9
2025-07	2025-07	2025-07-07	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-34.85	-36.38		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	10
2025-07	2025-07	2025-07-07	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-84.56	-88.27		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	11
2025-07	2025-07	2025-07-09	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-40.05	-41.81		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	12
2025-07	2025-07	2025-07-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.96		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	13
2025-07	2025-07	2025-07-10	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-23.73	-24.77		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	14
2025-07	2025-07	2025-07-11	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-36.99	-38.61		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	15
2025-07	2025-07	2025-07-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-92.08	-96.12		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	16
2025-07	2025-07	2025-07-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-123.17		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	17
2025-07	2025-07	2025-07-12	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-25.97	-27.11		Sam		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	18
2025-07	2025-07	2025-07-13	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-87.42	-91.25		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	19
2025-07	2025-07	2025-07-13	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-72.34	-75.51		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	20
2025-07	2025-07	2025-07-13	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-15.64	-16.33		Sam		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	21
2025-07	2025-07	2025-07-14	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-52.33	-54.62		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	22
2025-07	2025-07	2025-07-14	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-35.41	-36.96		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	23
2025-07	2025-07	2025-07-15	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	921.02	961.41	Sam			f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	24
2025-07	2025-07	2025-07-15	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-15.26	-15.93		Sam		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	25
2025-07	2025-07	2025-07-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-287.06		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	26
2025-07	2025-07	2025-07-18	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-255.18	-266.37		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	27
2025-07	2025-07	2025-07-18	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-28.01	-29.24		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	28
2025-07	2025-07	2025-07-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-130.80	-136.54		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	29
2025-07	2025-07	2025-07-18	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-62.95	-65.71		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	30
2025-07	2025-07	2025-07-18	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-43.22	-45.12		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	31
2025-07	2025-07	2025-07-18	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2045.96	Rosie		Hobbiton Mill	f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	32
2025-07	2025-07	2025-07-19	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-124.82	-130.29		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	33
2025-07	2025-07	2025-07-19	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-32.12	-33.53		Rosie		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	34
2025-07	2025-07	2025-07-20	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-66.71	-69.64		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	35
2025-07	2025-07	2025-07-20	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1208.85	1261.87	Sam			f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	36
2025-07	2025-07	2025-07-21	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-22.62	-23.61		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	37
2025-07	2025-07	2025-07-21	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-34.35	-35.86		Rosie		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	38
2025-07	2025-07	2025-07-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-49.16	-51.32		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	39
2025-07	2025-07	2025-07-22	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-28.12	-29.35		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	40
2025-07	2025-07	2025-07-22	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-37.72	-39.37		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	41
2025-07	2025-07	2025-07-22	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-36.64	-38.25		Sam		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	42
2025-07	2025-07	2025-07-24	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-35.33	-36.88		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	43
2025-07	2025-07	2025-07-24	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-26.02	-27.16		Rosie		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	44
2025-07	2025-07	2025-07-25	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-28.67	-29.93		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	45
2025-07	2025-07	2025-07-27	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-89.26	-93.17		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	46
2025-07	2025-07	2025-07-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-81.74	-85.32		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	47
2025-07	2025-07	2025-07-28	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-15.56	-16.24		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	48
2025-07	2025-07	2025-07-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-55.09	-57.51		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	49
2025-07	2025-07	2025-07-28	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-13.33	-13.91		Household		f	f	\N	t	f		db-07-2025-EveryDollar-Transactions.csv	50
2025-08	2025-08	2025-08-01	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-71.02	-73.88		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	2
2025-08	2025-08	2025-08-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1508.34		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	3
2025-08	2025-08	2025-08-01	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-51.53	-53.60		Rosie		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	4
2025-08	2025-08	2025-08-01	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2038.86	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-08-2025-EveryDollar-Transactions.csv	5
2025-08	2025-08	2025-08-02	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-45.16	-46.98		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	6
2025-08	2025-08	2025-08-02	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	599.26	623.37	Sam			f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	7
2025-08	2025-08	2025-08-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-312.07		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	8
2025-08	2025-08	2025-08-04	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-64.51	-67.11		Sam		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	9
2025-08	2025-08	2025-08-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-395.29		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	10
2025-08	2025-08	2025-08-05	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-81.03	-84.29		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	11
2025-08	2025-08	2025-08-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.62		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	12
2025-08	2025-08	2025-08-07	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-56.57	-58.85		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	13
2025-08	2025-08	2025-08-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-50.33	-52.35		Rosie		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	15
2025-08	2025-08	2025-08-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.89		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	16
2025-08	2025-08	2025-08-09	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	631.93	657.35	Sam			f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	17
2025-08	2025-08	2025-08-09	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-53.66	-55.82		Sam		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	18
2025-08	2025-08	2025-08-10	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-68.86	-71.63		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	19
2025-08	2025-08	2025-08-10	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-32.34	-33.64		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	20
2025-08	2025-08	2025-08-10	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	740.88	770.69	Sam			f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	21
2025-08	2025-08	2025-08-10	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-17.89	-18.61		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	22
2025-08	2025-08	2025-08-11	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-14.11	-14.68		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	23
2025-08	2025-08	2025-08-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-122.75		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	24
2025-08	2025-08	2025-08-13	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-72.59	-75.51		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	25
2025-08	2025-08	2025-08-14	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-28.17	-29.30		Rosie		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	26
2025-08	2025-08	2025-08-15	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2038.86	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-08-2025-EveryDollar-Transactions.csv	27
2025-08	2025-08	2025-08-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-286.06		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	28
2025-08	2025-08	2025-08-16	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-64.55	-67.15		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	29
2025-08	2025-08	2025-08-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-129.63	-134.85		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	30
2025-08	2025-08	2025-08-19	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-121.22	-126.10		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	31
2025-08	2025-08	2025-08-19	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-36.85	-38.33		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	32
2025-08	2025-08	2025-08-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-48.36	-50.31		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	34
2025-08	2025-08	2025-08-22	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-83.61	-86.97		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	35
2025-08	2025-08	2025-08-22	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-56.55	-58.83		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	36
2025-08	2025-08	2025-08-22	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-47.27	-49.17		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	37
2025-08	2025-08	2025-08-25	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-63.31	-65.86		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	38
2025-08	2025-08	2025-08-26	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-34.08	-35.45		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	39
2025-08	2025-08	2025-08-26	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-55.71	-57.95		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	40
2025-08	2025-08	2025-08-27	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-35.45	-36.88		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	41
2025-08	2025-08	2025-08-28	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-81.88	-85.17		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	42
2025-08	2025-08	2025-08-28	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-80.19	-83.42		Household		f	f	\N	t	f		db-08-2025-EveryDollar-Transactions.csv	43
2025-08	2025-08	2025-08-29	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2038.86	Rosie		Hobbiton Mill	f	f	\N	t	t	three-paycheck month	db-08-2025-EveryDollar-Transactions.csv	44
2025-09	2025-09	2025-09-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1450.00	-1503.90		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	2
2025-09	2025-09	2025-09-02	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-116.87	-121.21		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	3
2025-09	2025-09	2025-09-03	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-52.13	-54.07		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	4
2025-09	2025-09	2025-09-03	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-10.94	-11.35		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	5
2025-09	2025-09	2025-09-04	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-213.29	-221.22		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	6
2025-09	2025-09	2025-09-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-311.15		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	7
2025-09	2025-09	2025-09-05	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-103.55	-107.40		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	8
2025-09	2025-09	2025-09-05	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-17.49	-18.14		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	9
2025-09	2025-09	2025-09-05	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-16.79	-17.41		Sam		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	10
2025-09	2025-09	2025-09-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.42		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	11
2025-09	2025-09	2025-09-06	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-17.48	-18.13		Sam		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	12
2025-09	2025-09	2025-09-07	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-37.93	-39.34		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	13
2025-09	2025-09	2025-09-07	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-35.93	-37.27		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	14
2025-09	2025-09	2025-09-07	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-82.84	-85.92		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	15
2025-09	2025-09	2025-09-09	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-166.71	-172.91		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	16
2025-09	2025-09	2025-09-09	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-116.90	-121.25		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	17
2025-09	2025-09	2025-09-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.82		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	18
2025-09	2025-09	2025-09-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-71.01	-73.65		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	19
2025-09	2025-09	2025-09-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-122.39		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	20
2025-09	2025-09	2025-09-12	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-26.67	-27.66		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	21
2025-09	2025-09	2025-09-12	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2032.86	Rosie		Hobbiton Mill	f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	22
2025-09	2025-09	2025-09-13	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-24.34	-25.24		Sam		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	23
2025-09	2025-09	2025-09-14	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-108.03	-112.05		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	24
2025-09	2025-09	2025-09-14	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-39.28	-40.74		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	25
2025-09	2025-09	2025-09-15	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-73.97	-76.72		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	26
2025-09	2025-09	2025-09-15	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-17.35	-17.99		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	27
2025-09	2025-09	2025-09-15	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-35.46	-36.78		Rosie		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	28
2025-09	2025-09	2025-09-15	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-11.10	-11.51		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	29
2025-09	2025-09	2025-09-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-285.22		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	30
2025-09	2025-09	2025-09-16	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-43.13	-44.73		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	31
2025-09	2025-09	2025-09-17	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-53.20	-55.18		Rosie		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	32
2025-09	2025-09	2025-09-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-97.73	-101.36		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	33
2025-09	2025-09	2025-09-18	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-27.44	-28.46		Sam		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	34
2025-09	2025-09	2025-09-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-44.60	-46.26		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	35
2025-09	2025-09	2025-09-23	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-24.11	-25.01		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	36
2025-09	2025-09	2025-09-25	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-51.07	-52.97		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	37
2025-09	2025-09	2025-09-25	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-20.90	-21.68		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	38
2025-09	2025-09	2025-09-26	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-34.75	-36.04		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	39
2025-09	2025-09	2025-09-26	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2032.86	Rosie		Hobbiton Mill	f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	40
2025-09	2025-09	2025-09-27	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	2187.58	2268.90	Sam			f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	41
2025-09	2025-09	2025-09-28	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-113.91	-118.14		Household		f	f	\N	t	f		db-09-2025-EveryDollar-Transactions.csv	42
2025-10	2025-10	2025-10-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1579.70		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	2
2025-10	2025-10	2025-10-03	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-55.05	-57.02		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	3
2025-10	2025-10	2025-10-03	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-72.69	-75.30		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	4
2025-10	2025-10	2025-10-03	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-60.05	-62.20		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	5
2025-10	2025-10	2025-10-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-310.76		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	6
2025-10	2025-10	2025-10-04	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-46.23	-47.89		Sam		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	7
2025-10	2025-10	2025-10-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-393.63		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	8
2025-10	2025-10	2025-10-05	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-62.16	-64.39		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	9
2025-10	2025-10	2025-10-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.33		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	10
2025-10	2025-10	2025-10-06	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-15.05	-15.59		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	11
2025-10	2025-10	2025-10-08	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-15.67	-16.23		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	12
2025-10	2025-10	2025-10-08	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-85.33	-88.39		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	13
2025-10	2025-10	2025-10-08	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-23.86	-24.72		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	14
2025-10	2025-10	2025-10-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-38.27	-39.64		Rosie		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	15
2025-10	2025-10	2025-10-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.79		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	16
2025-10	2025-10	2025-10-10	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-36.45	-37.76		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	17
2025-10	2025-10	2025-10-10	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2030.30	Rosie		Hobbiton Mill	f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	18
2025-10	2025-10	2025-10-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-49.51	-51.29		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	19
2025-10	2025-10	2025-10-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-122.23		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	20
2025-10	2025-10	2025-10-12	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-67.22	-69.63		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	21
2025-10	2025-10	2025-10-12	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-32.45	-33.61		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	22
2025-10	2025-10	2025-10-12	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-53.73	-55.66		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	23
2025-10	2025-10	2025-10-13	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-73.74	-76.38		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	24
2025-10	2025-10	2025-10-14	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-69.53	-72.02		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	25
2025-10	2025-10	2025-10-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-284.86		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	26
2025-10	2025-10	2025-10-16	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-82.17	-85.12		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	27
2025-10	2025-10	2025-10-16	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-19.73	-20.44		Sam		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	28
2025-10	2025-10	2025-10-17	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-51.35	-53.19		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	29
2025-10	2025-10	2025-10-17	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-69.59	-72.09		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	30
2025-10	2025-10	2025-10-17	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	2021.62	2094.13	Sam			f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	31
2025-10	2025-10	2025-10-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-102.71	-106.39		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	32
2025-10	2025-10	2025-10-18	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-44.67	-46.27		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	33
2025-10	2025-10	2025-10-18	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-38.28	-39.65		Rosie		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	34
2025-10	2025-10	2025-10-19	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-26.21	-27.15		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	35
2025-10	2025-10	2025-10-19	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-27.43	-28.41		Sam		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	36
2025-10	2025-10	2025-10-20	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-68.44	-70.89		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	37
2025-10	2025-10	2025-10-20	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-26.98	-27.95		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	38
2025-10	2025-10	2025-10-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-45.87	-47.52		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	39
2025-10	2025-10	2025-10-22	Household	Household Supplies	Expense	Household Supplies	Household	expense	Tuckborough Timber	Tuckborough Timber	-36.46	-37.77		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	40
2025-10	2025-10	2025-10-23	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-33.20	-34.39		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	41
2025-10	2025-10	2025-10-24	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2030.30	Rosie		Hobbiton Mill	f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	42
2025-10	2025-10	2025-10-25	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-16.95	-17.56		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	43
2025-10	2025-10	2025-10-26	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-15.91	-16.48		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	44
2025-10	2025-10	2025-10-26	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-37.36	-38.70		Rosie		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	45
2025-10	2025-10	2025-10-27	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-34.23	-35.46		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	46
2025-10	2025-10	2025-10-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-105.35	-109.13		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	47
2025-10	2025-10	2025-10-28	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-29.16	-30.21		Household		f	f	\N	t	f		db-10-2025-EveryDollar-Transactions.csv	48
2025-11	2025-11	2025-11-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1577.71		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	2
2025-11	2025-11	2025-11-01	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	373.56	386.47	Sam			f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	3
2025-11	2025-11	2025-11-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-310.37		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	4
2025-11	2025-11	2025-11-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-393.13		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	5
2025-11	2025-11	2025-11-05	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-61.63	-63.76		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	6
2025-11	2025-11	2025-11-06	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-34.16	-35.34		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	7
2025-11	2025-11	2025-11-06	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-69.29	-71.68		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	8
2025-11	2025-11	2025-11-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.25		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	9
2025-11	2025-11	2025-11-07	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2027.74	Rosie		Hobbiton Mill	f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	10
2025-11	2025-11	2025-11-08	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-50.75	-52.50		Rosie		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	11
2025-11	2025-11	2025-11-09	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-52.15	-53.95		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	12
2025-11	2025-11	2025-11-09	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-43.62	-45.13		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	13
2025-11	2025-11	2025-11-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.76		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	14
2025-11	2025-11	2025-11-09	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-36.11	-37.36		Rosie		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	15
2025-11	2025-11	2025-11-10	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	636.76	658.77	Sam			f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	16
2025-11	2025-11	2025-11-10	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-22.04	-22.80		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	17
2025-11	2025-11	2025-11-11	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-91.98	-95.16		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	18
2025-11	2025-11	2025-11-11	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-73.01	-75.53		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	19
2025-11	2025-11	2025-11-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-122.08		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	20
2025-11	2025-11	2025-11-14	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-48.36	-50.03		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	21
2025-11	2025-11	2025-11-15	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-25.38	-26.26		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	22
2025-11	2025-11	2025-11-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-284.50		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	23
2025-11	2025-11	2025-11-16	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-52.15	-53.95		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	24
2025-11	2025-11	2025-11-17	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-31.19	-32.27		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	25
2025-11	2025-11	2025-11-17	Income	Sam Contract Income	Income	Contract Income	Income	income	Sackville Estates	Sackville Estates	772.62	799.32	Sam			f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	26
2025-11	2025-11	2025-11-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-89.96	-93.07		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	27
2025-11	2025-11	2025-11-18	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-41.72	-43.16		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	28
2025-11	2025-11	2025-11-18	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-30.87	-31.94		Rosie		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	29
2025-11	2025-11	2025-11-19	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-43.34	-44.84		Sam		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	30
2025-11	2025-11	2025-11-20	Fun	Date Night	Expense	Eating Out	Fun	expense	Transfer to Holiday	Transfer To Holiday	-60.00	-62.07		Household		f	f	\N	t	t	covered the toy fund	db-11-2025-EveryDollar-Transactions.csv	31
2025-11	2025-11	2025-11-20	Savings	Holiday	Expense	Holiday	Savings	expense	Transfer from Date Night	Transfer From Date Night	60.00	62.07		Household		f	f	\N	t	t	covered the toy fund	db-11-2025-EveryDollar-Transactions.csv	32
2025-11	2025-11	2025-11-20	Household	Household Supplies	Expense	Household Supplies	Household	expense	Bywater Hardware	Bywater Hardware	-103.03	-106.59		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	33
2025-11	2025-11	2025-11-21	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2027.74	Rosie		Hobbiton Mill	f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	34
2025-11	2025-11	2025-11-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-49.87	-51.59		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	35
2025-11	2025-11	2025-11-22	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-32.67	-33.80		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	36
2025-11	2025-11	2025-11-23	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-51.29	-53.06		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	37
2025-11	2025-11	2025-11-23	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-47.78	-49.43		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	38
2025-11	2025-11	2025-11-23	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-34.18	-35.36		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	39
2025-11	2025-11	2025-11-23	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-18.19	-18.82		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	40
2025-11	2025-11	2025-11-23	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-9.96	-10.30		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	41
2025-11	2025-11	2025-11-24	Health	Medicine	Expense	Medicine	Health	expense	Healing Hands Apothecary	Healing Hands Apothecary	-49.05	-50.75		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	42
2025-11	2025-11	2025-11-25	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-73.64	-76.19		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	43
2025-11	2025-11	2025-11-25	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-90.08	-93.19		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	44
2025-11	2025-11	2025-11-25	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Westfarthing Mail Order	Westfarthing Mail Order	-47.37	-49.01		Sam		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	45
2025-11	2025-11	2025-11-26	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-90.08	-93.19		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	46
2025-11	2025-11	2025-11-28	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-75.17	-77.77		Household		f	f	\N	t	f		db-11-2025-EveryDollar-Transactions.csv	47
2025-12	2025-12	2025-12-01	Food	Eating Out	Expense	Eating Out	Food	expense	Prancing Pony Takeaway	Prancing Pony Takeaway	-21.54	-22.22		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	2
2025-12	2025-12	2025-12-01	Housing	Rent	Expense	Rent	Housing	expense	Bywater Property Co	Bywater Property Co	-1525.00	-1573.02		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	3
2025-12	2025-12	2025-12-02	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-38.11	-39.31		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	4
2025-12	2025-12	2025-12-03	Fun	Date Night	Expense	Eating Out	Fun	expense	Hobbiton Picture House	Hobbiton Picture House	-53.63	-55.32		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	5
2025-12	2025-12	2025-12-03	Transportation	Fuel	Expense	Fuel	Transportation	expense	Shire Fuel Stop	Shire Fuel Stop	-30.11	-31.06		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	6
2025-12	2025-12	2025-12-04	Savings	Emergency Fund	Expense	Emergency Fund	Savings	expense	Green Hills Credit Union	Green Hills Credit Union	-300.00	-309.45		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	8
2025-12	2025-12	2025-12-05	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-380.00	-391.97		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	10
2025-12	2025-12	2025-12-05	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-127.84	-131.87		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	11
2025-12	2025-12	2025-12-05	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2021.72	Rosie		Hobbiton Mill	f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	12
2025-12	2025-12	2025-12-05	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Bywater Songbook	Bywater Songbook	-14.38	-14.83		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	13
2025-12	2025-12	2025-12-06	Utilities	Internet	Expense	Internet	Utilities	expense	Hobbit Hole Fibre	Hobbit Hole Fibre	-65.00	-67.05		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	14
2025-12	2025-12	2025-12-06	Health	Medicine	Expense	Medicine	Health	expense	Michel Delving Chemist	Michel Delving Chemist	-47.33	-48.82		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	15
2025-12	2025-12	2025-12-06	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-72.32	-74.60		Rosie		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	16
2025-12	2025-12	2025-12-06	Subscriptions	Streaming	Expense	Streaming	Subscriptions	expense	Hobbiton Picture Stream	Hobbiton Picture Stream	-17.62	-18.17		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	17
2025-12	2025-12	2025-12-07	Fun	Date Night	Expense	Eating Out	Fun	expense	Green Dragon Inn	Green Dragon Inn	-42.35	-43.68		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	18
2025-12	2025-12	2025-12-09	Transportation	Car Maintenance	Expense	Car Maintenance	Transportation	expense	Gamgee & Sons Garage	Gamgee & Sons Garage	-157.18	-162.13		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	19
2025-12	2025-12	2025-12-09	Insurance	Renters Insurance	Expense	Renters Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-22.00	-22.69		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	20
2025-12	2025-12	2025-12-09	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Bywater Books	Bywater Books	-37.80	-38.99		Rosie		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	21
2025-12	2025-12	2025-12-10	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-88.74	-91.53		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	22
2025-12	2025-12	2025-12-10	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Green Dragon Inn	Green Dragon Inn	-42.51	-43.85		Sam		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	23
2025-12	2025-12	2025-12-11	Household	Household Supplies	Expense	Household Supplies	Household	expense	Michel Delving Emporium	Michel Delving Emporium	-64.76	-66.80		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	24
2025-12	2025-12	2025-12-12	Insurance	Car Insurance	Expense	Car Insurance	Insurance	expense	Brandybuck Mutual	Brandybuck Mutual	-118.00	-121.72		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	25
2025-12	2025-12	2025-12-12	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-27.44	-28.30		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	26
2025-12	2025-12	2025-12-12	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-67.71	-69.84		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	27
2025-12	2025-12	2025-12-14	Food	Groceries	Expense	Groceries	Food	expense	BYWATER MARKET #0412	Bywater Market	-150.40	-155.14		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	28
2025-12	2025-12	2025-12-14	Personal	Sam Fun Money	Expense	Sam Fun Money	Personal	expense	Bywater Seeds & Bulbs	Bywater Seeds & Bulbs	-41.82	-43.14		Sam		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	29
2025-12	2025-12	2025-12-15	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-12.96	-13.37		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	30
2025-12	2025-12	2025-12-15	Savings	Holiday	Expense	Holiday	Savings	expense	Westfarthing Mail Order	Westfarthing Mail Order	-83.81	-86.45		Household		f	f	\N	t	t	holiday	db-12-2025-EveryDollar-Transactions.csv	31
2025-12	2025-12	2025-12-15	Debt	Student Loan	Expense	Student Loan	Debt	debt	Lembas Loan Servicing	Lembas Loan Servicing	-275.00	-283.66		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	32
2025-12	2025-12	2025-12-16	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-24.99	-25.78		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	33
2025-12	2025-12	2025-12-16	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-15.80	-16.30		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	34
2025-12	2025-12	2025-12-17	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-30.87	-31.84		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	35
2025-12	2025-12	2025-12-17	Income	Sam Contract Income	Income	Contract Income	Income	income	Gaffer's Garden Works	Gaffer'S Garden Works	1644.92	1696.72	Sam			f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	36
2025-12	2025-12	2025-12-18	Utilities	Electric	Expense	Electric	Utilities	expense	SHIRE POWER & LIGHT	Shire Power & Light	-124.34	-128.26		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	37
2025-12	2025-12	2025-12-19	Income	Rosie Paycheck	Income	Paycheck	Income	income	HOBBITON MILL PAYROLL	Hobbiton Mill	1960.00	2021.72	Rosie		Hobbiton Mill	f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	38
2025-12	2025-12	2025-12-20	Savings	Holiday	Expense	Holiday	Savings	expense	Hobbiton Toys	Hobbiton Toys	-187.07	-192.96		Household		f	f	\N	t	t	holiday	db-12-2025-EveryDollar-Transactions.csv	39
2025-12	2025-12	2025-12-21	Utilities	Water	Expense	Water	Utilities	expense	Bywater Water Works	Bywater Water Works	-43.27	-44.63		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	40
2025-12	2025-12	2025-12-22	Savings	Holiday	Expense	Holiday	Savings	expense	Bywater Market	Bywater Market	-109.12	-112.56		Household		f	f	\N	t	t	holiday	db-12-2025-EveryDollar-Transactions.csv	41
2025-12	2025-12	2025-12-24	Personal	Rosie Fun Money	Expense	Rosie Fun Money	Personal	expense	Tea and Biscuits Cafe	Tea And Biscuits Cafe	-33.69	-34.75		Rosie		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	42
2025-12	2025-12	2025-12-25	Food	Eating Out	Expense	Eating Out	Food	expense	GREEN DRAGON INN 8812	Green Dragon Inn	-24.70	-25.48		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	43
2025-12	2025-12	2025-12-26	Food	Groceries	Expense	Groceries	Food	expense	Farmer Maggot's Farm Stand	Farmer Maggot'S Farm Stand	-112.80	-116.35		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	44
2025-12	2025-12	2025-12-27	Giving	Charity	Expense	Generosity	Giving	expense	Bywater Parish Alms	Bywater Parish Alms	-200.00	-206.30		Household		f	f	\N	t	t	holiday	db-12-2025-EveryDollar-Transactions.csv	45
2025-12	2025-12	2025-12-27	Transportation	Fuel	Expense	Fuel	Transportation	expense	Frogmorton Fuel	Frogmorton Fuel	-29.74	-30.68		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	46
2025-12	2025-12	2025-12-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-111.30	-114.80		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	47
2025-12	2025-12	2025-12-27	Food	Groceries	Expense	Groceries	Food	expense	Overhill Greengrocer	Overhill Greengrocer	-64.67	-66.71		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	48
2025-12	2025-12	2025-12-28	Food	Eating Out	Expense	Eating Out	Food	expense	Michel Delving Kitchen	Michel Delving Kitchen	-18.38	-18.96		Household		f	f	\N	t	f		db-12-2025-EveryDollar-Transactions.csv	49
\.


--
-- Data for Name: life_events; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.life_events (month, label) FROM stdin;
2025-03	Sam takes on garden contracts
2025-07	Rosie promoted at Hobbiton Mill
2025-10	Moved to a bigger hole, rent goes up
2026-02	Elanor is born
\.


--
-- Data for Name: review_jobs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.review_jobs (id, month, state, requested_by, provider, created_at, started_at, finished_at, sections, error) FROM stdin;
\.


--
-- Data for Name: reviews; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.reviews (month, generated_at, model, sections, prompt, hand_edited_at) FROM stdin;
\.


--
-- Data for Name: schema_migrations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.schema_migrations (filename, applied_at) FROM stdin;
0001_baseline.sql	2026-12-01 21:40:55.325523+00
0005_build_findings.sql	2026-12-01 21:40:55.35135+00
0010_auth_sessions.sql	2026-12-01 21:40:55.352734+00
0011_auth_session_groups.sql	2026-12-01 21:40:55.3565+00
0016_review_hand_edits.sql	2026-12-01 21:40:55.357499+00
0020_goal_confirmed_at.sql	2026-12-01 21:40:55.358335+00
0022_source_file_history.sql	2026-12-01 21:40:55.359141+00
0029_upload_results.sql	2026-12-01 21:40:55.362014+00
0034_api_tokens.sql	2026-12-01 21:40:55.364293+00
0035_webhook_deliveries.sql	2026-12-01 21:40:55.367608+00
0096_source_profiles.sql	2026-12-01 21:40:55.371561+00
0124_review_jobs.sql	2026-12-01 21:40:55.377983+00
\.


--
-- Data for Name: settings; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.settings (key, value, updated_at) FROM stdin;
rules	{"people": ["Rosie", "Sam"], "employers": [{"name": "Hobbiton Mill", "match": "hobbiton mill"}], "catchall_items": ["Emergency Fund", "Holiday", "Generosity"], "merchant_rules": [["green dragon", "Green Dragon Inn"], ["bywater market", "Bywater Market"], ["shire power", "Shire Power & Light"]], "income_by_person": {"Sam": ["Contract Income"], "Rosie": ["Paycheck"]}, "goal_savings_groups": ["Savings"], "payer_prefix_by_person": {"Sam": ["Sam "], "Rosie": ["Rosie "]}}	2026-12-01 21:40:55.385951+00
household	{"name": "Sample Household", "theme": "homestead", "title": "Sample Household Ledger", "locale": "en-US", "currency": "USD"}	2026-12-01 21:40:55.402454+00
\.


--
-- Data for Name: source_file_history; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.source_file_history (id, kind, budget_month, filename, sha256, row_count, uploaded_at, uploaded_by, event, event_at, event_by) FROM stdin;
\.


--
-- Data for Name: source_files; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.source_files (id, kind, budget_month, filename, sha256, row_count, uploaded_at, uploaded_by, profile_id, content) FROM stdin;
1	budget_items	2025-01	5ca1ab1e-01-2025-EveryDollar-BudgetItems.csv	d7e891b0c64ed7d87c2218eb3eef3635f9fcf67d44fa5076f0cf73a3a6b50a39	23	2026-12-01 21:40:55.403322+00	import	\N	\N
2	transactions	2025-01	5ca1ab1e-01-2025-EveryDollar-Transactions.csv	9d09728469f1a201436a82d0640ac878f5abf6548f3233ce42d3d75ee93f1b01	46	2026-12-01 21:40:55.408742+00	import	\N	\N
3	budget_items	2026-01	5ca1ab1e-01-2026-EveryDollar-BudgetItems.csv	e5a9ceeb9818dbcbf136a098b866a601637f0240478c18a6eb7f757d545184d2	23	2026-12-01 21:40:55.411489+00	import	\N	\N
4	transactions	2026-01	5ca1ab1e-01-2026-EveryDollar-Transactions.csv	125d9f2ca49d0742e3836afd2eda0a07ee8f3da475b101e42cbaee1bbd56ed4b	48	2026-12-01 21:40:55.413487+00	import	\N	\N
5	budget_items	2025-02	5ca1ab1e-02-2025-EveryDollar-BudgetItems.csv	53f29ae91fc908697315950ea068e842ff62aad8c488a0c195799dbfb7f83450	23	2026-12-01 21:40:55.415623+00	import	\N	\N
6	transactions	2025-02	5ca1ab1e-02-2025-EveryDollar-Transactions.csv	e4838ff334f2b7c2a47ce337f8401c65ed1fad5020ea2a38564d2c7bb3029d0c	45	2026-12-01 21:40:55.417336+00	import	\N	\N
7	budget_items	2026-02	5ca1ab1e-02-2026-EveryDollar-BudgetItems.csv	a94915415e0a503af9ae9e71093715465248071a9fe8ca49bd35a4d7ca3b3c80	23	2026-12-01 21:40:55.419324+00	import	\N	\N
8	transactions	2026-02	5ca1ab1e-02-2026-EveryDollar-Transactions.csv	40324fb32969561c3e80148e4a245457429ee46cf9ca67559833d88c1b16b167	48	2026-12-01 21:40:55.421161+00	import	\N	\N
9	budget_items	2025-03	5ca1ab1e-03-2025-EveryDollar-BudgetItems.csv	dd43029fc870b02f7e9bc87bcd17ded67db7b8c7d4e9fe58b1716f174596c986	23	2026-12-01 21:40:55.423056+00	import	\N	\N
10	transactions	2025-03	5ca1ab1e-03-2025-EveryDollar-Transactions.csv	d95f4a42704226a2498d849b19006fd3f0c294912aac4dfa5a1ef9fae58b6e49	43	2026-12-01 21:40:55.424569+00	import	\N	\N
11	budget_items	2026-03	5ca1ab1e-03-2026-EveryDollar-BudgetItems.csv	d14b7556d99faf7ee7c2143dfc4f8ca3d318c8ea74e183e0be3df008b13a9d76	23	2026-12-01 21:40:55.426208+00	import	\N	\N
12	transactions	2026-03	5ca1ab1e-03-2026-EveryDollar-Transactions.csv	374a3e7749c92247d210169a14e0c4a8a4a7c8b4ab74356b59fa71cf62138949	44	2026-12-01 21:40:55.427552+00	import	\N	\N
13	budget_items	2025-04	5ca1ab1e-04-2025-EveryDollar-BudgetItems.csv	fd16ca29afd3c23fc9c2f22a0f070ef6b46eeab28bc232663720b15002b34836	23	2026-12-01 21:40:55.429211+00	import	\N	\N
14	transactions	2025-04	5ca1ab1e-04-2025-EveryDollar-Transactions.csv	59a868111f8dec6ff146f5222479da994dc7d9c3bbff3a25ed3d0b56b6b08b83	48	2026-12-01 21:40:55.430421+00	import	\N	\N
15	budget_items	2026-04	5ca1ab1e-04-2026-EveryDollar-BudgetItems.csv	568e2c47ae5a4f80546c4ebea259f344c8e78c19667bf14f3d603f0b6041dd37	23	2026-12-01 21:40:55.432322+00	import	\N	\N
16	transactions	2026-04	5ca1ab1e-04-2026-EveryDollar-Transactions.csv	bed4ce76c344af1681b4fc28d01a0d5bad496753eaafd489fbb1f4e3800a95a5	51	2026-12-01 21:40:55.434088+00	import	\N	\N
17	budget_items	2025-05	5ca1ab1e-05-2025-EveryDollar-BudgetItems.csv	468dd74f6dca474a05198be1f2f276f0eb77cb6b22f66ecb01697b5e797d75bb	23	2026-12-01 21:40:55.436251+00	import	\N	\N
18	transactions	2025-05	5ca1ab1e-05-2025-EveryDollar-Transactions.csv	590c198200a6810ee8a30b695d142c0c2c3783d5f801f918bc48dd7522e728e5	46	2026-12-01 21:40:55.438177+00	import	\N	\N
19	budget_items	2026-05	5ca1ab1e-05-2026-EveryDollar-BudgetItems.csv	58dbdb953d625fcb32f8ef18a255b0a6cd9f828a0c6b1cd0325928d104df61bb	23	2026-12-01 21:40:55.440056+00	import	\N	\N
20	transactions	2026-05	5ca1ab1e-05-2026-EveryDollar-Transactions.csv	654f83c55835a8fca0e0199e738809c87657af1b9db65ca787c2d5035f818e50	50	2026-12-01 21:40:55.441536+00	import	\N	\N
21	budget_items	2025-06	5ca1ab1e-06-2025-EveryDollar-BudgetItems.csv	2777d364d2bfb6062362daff2be5aea4bc7f131eb684d4e0e32de86e2d98ccb3	23	2026-12-01 21:40:55.443337+00	import	\N	\N
22	transactions	2025-06	5ca1ab1e-06-2025-EveryDollar-Transactions.csv	8440f7a822733e68fbbefd5437ce3c0149635f3bcdfc3fced96e2341415d0ba0	48	2026-12-01 21:40:55.44477+00	import	\N	\N
23	budget_items	2026-06	5ca1ab1e-06-2026-EveryDollar-BudgetItems.csv	46007cdeb93b54e9be171defdabd95650ffc0c0c4f6313523670c88b81cd3e54	23	2026-12-01 21:40:55.446472+00	import	\N	\N
24	transactions	2026-06	5ca1ab1e-06-2026-EveryDollar-Transactions.csv	c6bfe59f433e0ea2cccae8a877c775e870128eb530de8d5561377d9066ecd679	43	2026-12-01 21:40:55.447888+00	import	\N	\N
25	budget_items	2025-07	5ca1ab1e-07-2025-EveryDollar-BudgetItems.csv	bf8140064629ba7c623f9d259c8af4a94cdf24c61d25cdb1bee50a769ced6c05	23	2026-12-01 21:40:55.44985+00	import	\N	\N
26	transactions	2025-07	5ca1ab1e-07-2025-EveryDollar-Transactions.csv	68dc63e9dadc679f8ee455d970e8f3ec18add9e9fe4176b24cd888bea26ed0e9	49	2026-12-01 21:40:55.45116+00	import	\N	\N
27	budget_items	2025-08	5ca1ab1e-08-2025-EveryDollar-BudgetItems.csv	38be32f1b16075e33afa58d8c27903198f165f6390fe890dd0b48082b61882f0	23	2026-12-01 21:40:55.453392+00	import	\N	\N
28	transactions	2025-08	5ca1ab1e-08-2025-EveryDollar-Transactions.csv	d80989f0880ae8e95878d86644d561238df7ed83720b43a7cf076d74c1a47f5a	43	2026-12-01 21:40:55.455111+00	import	\N	\N
29	budget_items	2025-09	5ca1ab1e-09-2025-EveryDollar-BudgetItems.csv	b720e4faf19507f2fee6aa402e68352f62077a214c910f8bc160c655a2cdc1b1	23	2026-12-01 21:40:55.457189+00	import	\N	\N
30	transactions	2025-09	5ca1ab1e-09-2025-EveryDollar-Transactions.csv	9d7dbb1c876a514e5289104d92745eb011041cc3a4f56662b1d425f2fd1576d0	41	2026-12-01 21:40:55.45894+00	import	\N	\N
31	budget_items	2025-10	5ca1ab1e-10-2025-EveryDollar-BudgetItems.csv	780dc7f95a2321a109a2c299f8c9ed7be0e124bec1b9502baa73e14cbd3beb31	23	2026-12-01 21:40:55.460629+00	import	\N	\N
32	transactions	2025-10	5ca1ab1e-10-2025-EveryDollar-Transactions.csv	1a700310dffd0eff9111cb4fdda19590ac66bad8f0630402be7ee58ed9153442	47	2026-12-01 21:40:55.46208+00	import	\N	\N
33	budget_items	2025-11	5ca1ab1e-11-2025-EveryDollar-BudgetItems.csv	10c38cfcdc52447124ec1b186bab789de6ae17eb3deb4eb1a5f75f855157d434	23	2026-12-01 21:40:55.463794+00	import	\N	\N
34	transactions	2025-11	5ca1ab1e-11-2025-EveryDollar-Transactions.csv	26a6257a93fa3d6795f195e60f5b4841fc308b5442156b8d1eef6083f730720d	46	2026-12-01 21:40:55.465138+00	import	\N	\N
35	budget_items	2025-12	5ca1ab1e-12-2025-EveryDollar-BudgetItems.csv	139c8160c3bb2766edc76022cf212e7a9753db9dc3e86affa43d701f16d751b0	23	2026-12-01 21:40:55.467245+00	import	\N	\N
36	transactions	2025-12	5ca1ab1e-12-2025-EveryDollar-Transactions.csv	8fcc62114a1bce7f2e30d1a2aa54e78ae80b87ad7d6e198edd20962d2bedc6b2	48	2026-12-01 21:40:55.469087+00	import	\N	\N
\.


--
-- Data for Name: source_profiles; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.source_profiles (id, name, spec, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.transactions (id, source_file_id, budget_month, row_no, grp, item, type, date, merchant, account, amount, note) FROM stdin;
1	2	2025-01	2	Housing	Rent	Expense	2025-01-01	Bywater Property Co	Bywater Checking	-1450.00	
2	2	2025-01	3	Transportation	Fuel	Expense	2025-01-02	Shire Fuel Stop	Bywater Checking	-44.74	
3	2	2025-01	4	Personal	Rosie Fun Money	Expense	2025-01-02	Westfarthing Mail Order	Bywater Checking	-26.57	
4	2	2025-01	5	Income	Rosie Paycheck	Income	2025-01-03	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	three-paycheck month
5	2	2025-01	6	Savings	Emergency Fund	Expense	2025-01-04	Green Hills Credit Union	Bywater Checking	-300.00	
6	2	2025-01	7	Food	Groceries	Expense	2025-01-04	Overhill Greengrocer	Bywater Checking	-48.16	
7	2	2025-01	8	Giving	Charity	Expense	2025-01-05	Bywater Parish Alms	Bywater Checking	-380.00	
8	2	2025-01	9	Food	Groceries	Expense	2025-01-05	BYWATER MARKET #0412	Bywater Checking	-84.77	
9	2	2025-01	10	Personal	Sam Fun Money	Expense	2025-01-05	Green Dragon Inn	Bywater Checking	-24.58	
10	2	2025-01	11	Transportation	Fuel	Expense	2025-01-06	Shire Fuel Stop	Bywater Checking	-27.87	
11	2	2025-01	12	Utilities	Internet	Expense	2025-01-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
12	2	2025-01	13	Food	Groceries	Expense	2025-01-07	BYWATER MARKET #0412	Bywater Checking	-60.71	
13	2	2025-01	14	Income	Sam Contract Income	Income	2025-01-07	Gaffer's Garden Works	Bywater Checking	1836.48	
14	2	2025-01	15	Personal	Sam Fun Money	Expense	2025-01-07	Westfarthing Mail Order	Bywater Checking	-24.90	
15	2	2025-01	16	Transportation	Fuel	Expense	2025-01-08	Shire Fuel Stop	Bywater Checking	-25.10	
16	2	2025-01	17	Household	Household Supplies	Expense	2025-01-08	Michel Delving Emporium	Bywater Checking	-40.50	
17	2	2025-01	18	Transportation	Fuel	Expense	2025-01-09	Shire Fuel Stop	Bywater Checking	-18.26	
18	2	2025-01	19	Insurance	Renters Insurance	Expense	2025-01-09	Brandybuck Mutual	Bywater Checking	-22.00	
19	2	2025-01	20	Fun	Date Night	Expense	2025-01-10	Hobbiton Picture House	Bywater Checking	-106.15	
20	2	2025-01	21	Food	Eating Out	Expense	2025-01-10	GREEN DRAGON INN 8812	Bywater Checking	-48.35	
21	2	2025-01	22	Food	Eating Out	Expense	2025-01-10	Michel Delving Kitchen	Bywater Checking	-37.43	
22	2	2025-01	23	Transportation	Fuel	Expense	2025-01-10	Shire Fuel Stop	Bywater Checking	-26.47	
23	2	2025-01	24	Food	Groceries	Expense	2025-01-10	Overhill Greengrocer	Bywater Checking	-89.35	
24	2	2025-01	25	Insurance	Car Insurance	Expense	2025-01-12	Brandybuck Mutual	Bywater Checking	-118.00	
25	2	2025-01	26	Food	Eating Out	Expense	2025-01-12	Michel Delving Kitchen	Bywater Checking	-36.91	
26	2	2025-01	27	Food	Groceries	Expense	2025-01-12	Farmer Maggot's Farm Stand	Bywater Checking	-50.40	
27	2	2025-01	28	Household	Household Supplies	Expense	2025-01-14	Bywater Hardware	Bywater Checking	-35.71	
28	2	2025-01	29	Food	Groceries	Expense	2025-01-15	Overhill Greengrocer	Bywater Checking	-104.25	
29	2	2025-01	30	Debt	Student Loan	Expense	2025-01-15	Lembas Loan Servicing	Bywater Checking	-275.00	
30	2	2025-01	31	Food	Groceries	Expense	2025-01-16	Overhill Greengrocer	Bywater Checking	-111.12	
31	2	2025-01	32	Income	Rosie Paycheck	Income	2025-01-17	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	three-paycheck month
32	2	2025-01	33	Utilities	Electric	Expense	2025-01-18	SHIRE POWER & LIGHT	Bywater Checking	-121.29	
33	2	2025-01	34	Food	Groceries	Expense	2025-01-19	Farmer Maggot's Farm Stand	Bywater Checking	-56.13	
34	2	2025-01	35	Personal	Sam Fun Money	Expense	2025-01-20	Westfarthing Mail Order	Bywater Checking	-34.24	
35	2	2025-01	36	Utilities	Water	Expense	2025-01-21	Bywater Water Works	Bywater Checking	-47.48	
36	2	2025-01	37	Food	Eating Out	Expense	2025-01-22	GREEN DRAGON INN 8812	Bywater Checking	-41.07	
37	2	2025-01	38	Personal	Rosie Fun Money	Expense	2025-01-22	Westfarthing Mail Order	Bywater Checking	-35.03	
38	2	2025-01	39	Personal	Rosie Fun Money	Expense	2025-01-23	Westfarthing Mail Order	Bywater Checking	-46.50	
39	2	2025-01	40	Personal	Sam Fun Money	Expense	2025-01-23	Westfarthing Mail Order	Bywater Checking	-31.47	
40	2	2025-01	41	Food	Groceries	Expense	2025-01-25	Overhill Greengrocer	Bywater Checking	-114.56	
41	2	2025-01	42	Health	Medicine	Expense	2025-01-25	Healing Hands Apothecary	Bywater Checking	-78.03	
42	2	2025-01	43	Subscriptions	Streaming	Expense	2025-01-25	Bywater Songbook	Bywater Checking	-14.72	
43	2	2025-01	44	Food	Eating Out	Expense	2025-01-26	Michel Delving Kitchen	Bywater Checking	-27.06	
44	2	2025-01	45	Subscriptions	Streaming	Expense	2025-01-26	Hobbiton Picture Stream	Bywater Checking	-17.28	
45	2	2025-01	46	Food	Groceries	Expense	2025-01-28	Overhill Greengrocer	Bywater Checking	-88.21	
46	2	2025-01	47	Income	Rosie Paycheck	Income	2025-01-31	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	three-paycheck month
47	4	2026-01	2	Giving	Charity	Expense	2026-01-01	Bywater Parish Alms	Bywater Checking	-240.58	
48	4	2026-01	3	Housing	Rent	Expense	2026-01-01	Bywater Property Co	Bywater Checking	-1525.00	
49	4	2026-01	4	Income	Rosie Paycheck	Income	2026-01-02	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
50	4	2026-01	5	Transportation	Fuel	Expense	2026-01-03	Shire Fuel Stop	Bywater Checking	-29.91	
51	4	2026-01	6	Household	Household Supplies	Expense	2026-01-03	Michel Delving Emporium	Bywater Checking	-31.89	
52	4	2026-01	7	Personal	Rosie Fun Money	Expense	2026-01-03	Bywater Books	Bywater Checking	-33.04	
53	4	2026-01	8	Savings	Emergency Fund	Expense	2026-01-04	Green Hills Credit Union	Bywater Checking	-300.00	
54	4	2026-01	9	Food	Groceries	Expense	2026-01-04	Farmer Maggot's Farm Stand	Bywater Checking	-83.08	
55	4	2026-01	10	Income	Sam Contract Income	Income	2026-01-05	Gaffer's Garden Works	Bywater Checking	1020.53	
56	4	2026-01	11	Other	Venmo Pass-Through	Income	2026-01-05	Venmo	Bywater Checking	25.16	paid back
57	4	2026-01	12	Utilities	Internet	Expense	2026-01-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
58	4	2026-01	13	Giving	Charity	Expense	2026-01-07	Bywater Parish Alms	Bywater Checking	-139.42	
59	4	2026-01	14	Food	Groceries	Expense	2026-01-08	BYWATER MARKET #0412	Bywater Checking	-84.94	
60	4	2026-01	15	Food	Groceries	Expense	2026-01-08	Farmer Maggot's Farm Stand	Bywater Checking	-81.12	
61	4	2026-01	16	Health	Medicine	Expense	2026-01-08	Healing Hands Apothecary	Bywater Checking	-31.38	
62	4	2026-01	17	Insurance	Renters Insurance	Expense	2026-01-09	Brandybuck Mutual	Bywater Checking	-22.00	
63	4	2026-01	18	Subscriptions	Streaming	Expense	2026-01-09	Hobbiton Picture Stream	Bywater Checking	-18.95	
64	4	2026-01	19	Food	Groceries	Expense	2026-01-10	Farmer Maggot's Farm Stand	Bywater Checking	-42.94	
65	4	2026-01	20	Insurance	Car Insurance	Expense	2026-01-12	Brandybuck Mutual	Bywater Checking	-118.00	
66	4	2026-01	21	Food	Eating Out	Expense	2026-01-12	GREEN DRAGON INN 8812	Bywater Checking	-21.88	
67	4	2026-01	22	Transportation	Fuel	Expense	2026-01-13	Shire Fuel Stop	Bywater Checking	-39.88	
68	4	2026-01	23	Debt	Student Loan	Expense	2026-01-15	Lembas Loan Servicing	Bywater Checking	-275.00	
69	4	2026-01	24	Food	Eating Out	Expense	2026-01-16	Michel Delving Kitchen	Bywater Checking	-34.37	
70	4	2026-01	25	Income	Rosie Paycheck	Income	2026-01-16	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
71	4	2026-01	26	Subscriptions	Streaming	Expense	2026-01-16	Bywater Songbook	Bywater Checking	-13.05	
72	4	2026-01	27	Food	Eating Out	Expense	2026-01-18	Michel Delving Kitchen	Bywater Checking	-28.12	
73	4	2026-01	28	Food	Eating Out	Expense	2026-01-18	Michel Delving Kitchen	Bywater Checking	-27.60	
74	4	2026-01	29	Utilities	Electric	Expense	2026-01-18	SHIRE POWER & LIGHT	Bywater Checking	-117.71	
75	4	2026-01	30	Food	Groceries	Expense	2026-01-18	BYWATER MARKET #0412	Bywater Checking	-77.30	
76	4	2026-01	31	Food	Eating Out	Expense	2026-01-19	Michel Delving Kitchen	Bywater Checking	-44.78	
77	4	2026-01	32	Transportation	Fuel	Expense	2026-01-19	Frogmorton Fuel	Bywater Checking	-31.60	
78	4	2026-01	33	Household	Household Supplies	Expense	2026-01-19	Michel Delving Emporium	Bywater Checking	-39.59	
79	4	2026-01	34	Personal	Rosie Fun Money	Expense	2026-01-19	Westfarthing Mail Order	Bywater Checking	-39.67	
80	4	2026-01	35	Personal	Sam Fun Money	Expense	2026-01-19	Westfarthing Mail Order	Bywater Checking	-65.51	
81	4	2026-01	36	Food	Groceries	Expense	2026-01-20	Overhill Greengrocer	Bywater Checking	-83.98	
82	4	2026-01	37	Food	Groceries	Expense	2026-01-20	Farmer Maggot's Farm Stand	Bywater Checking	-80.16	
83	4	2026-01	38	Personal	Rosie Fun Money	Expense	2026-01-21	Tea and Biscuits Cafe	Bywater Checking	-43.61	
84	4	2026-01	39	Utilities	Water	Expense	2026-01-21	Bywater Water Works	Bywater Checking	-46.43	
85	4	2026-01	40	Transportation	Fuel	Expense	2026-01-23	Frogmorton Fuel	Bywater Checking	-28.80	
86	4	2026-01	41	Personal	Sam Fun Money	Expense	2026-01-23	Bywater Seeds & Bulbs	Bywater Checking	-56.45	
87	4	2026-01	42	Food	Groceries	Expense	2026-01-24	Farmer Maggot's Farm Stand	Bywater Checking	-90.66	
88	4	2026-01	43	Other	Venmo Pass-Through	Expense	2026-01-25	Venmo	Bywater Checking	-25.16	dinner split
89	4	2026-01	44	Personal	Rosie Fun Money	Expense	2026-01-26	Bywater Books	Bywater Checking	-25.55	
90	4	2026-01	45	Transportation	Fuel	Expense	2026-01-27	Frogmorton Fuel	Bywater Checking	-30.46	
91	4	2026-01	46	Food	Groceries	Expense	2026-01-27	Overhill Greengrocer	Bywater Checking	-58.21	
92	4	2026-01	47	Income	Sam Contract Income	Income	2026-01-27	Sackville Estates	Bywater Checking	1123.74	
93	4	2026-01	48	Household	Household Supplies	Expense	2026-01-28	Tuckborough Timber	Bywater Checking	-28.61	
94	4	2026-01	49	Income	Rosie Paycheck	Income	2026-01-30	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
95	6	2025-02	2	Food	Groceries	Expense	2025-02-01	Farmer Maggot's Farm Stand	Bywater Checking	-77.15	
96	6	2025-02	3	Housing	Rent	Expense	2025-02-01	Bywater Property Co	Bywater Checking	-1450.00	
97	6	2025-02	4	Food	Groceries	Expense	2025-02-03	Overhill Greengrocer	Bywater Checking	-69.16	
98	6	2025-02	5	Personal	Sam Fun Money	Expense	2025-02-03	Bywater Seeds & Bulbs	Bywater Checking	-40.13	
99	6	2025-02	6	Savings	Emergency Fund	Expense	2025-02-04	Green Hills Credit Union	Bywater Checking	-300.00	
100	6	2025-02	7	Personal	Sam Fun Money	Expense	2025-02-04	Green Dragon Inn	Bywater Checking	-32.01	
101	6	2025-02	8	Giving	Charity	Expense	2025-02-05	Bywater Parish Alms	Bywater Checking	-380.00	
102	6	2025-02	9	Utilities	Internet	Expense	2025-02-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
103	6	2025-02	10	Personal	Sam Fun Money	Expense	2025-02-06	Bywater Seeds & Bulbs	Bywater Checking	-20.74	
104	6	2025-02	11	Food	Groceries	Expense	2025-02-07	Overhill Greengrocer	Bywater Checking	-55.86	
105	6	2025-02	12	Food	Groceries	Expense	2025-02-08	Farmer Maggot's Farm Stand	Bywater Checking	-82.47	
106	6	2025-02	13	Food	Groceries	Expense	2025-02-08	Overhill Greengrocer	Bywater Checking	-81.64	
107	6	2025-02	14	Personal	Rosie Fun Money	Expense	2025-02-08	Bywater Books	Bywater Checking	-27.83	
108	6	2025-02	15	Personal	Rosie Fun Money	Expense	2025-02-08	Westfarthing Mail Order	Bywater Checking	-26.57	
109	6	2025-02	16	Insurance	Renters Insurance	Expense	2025-02-09	Brandybuck Mutual	Bywater Checking	-22.00	
110	6	2025-02	17	Transportation	Fuel	Expense	2025-02-10	Shire Fuel Stop	Bywater Checking	-48.74	
111	6	2025-02	18	Transportation	Fuel	Expense	2025-02-10	Frogmorton Fuel	Bywater Checking	-39.92	
112	6	2025-02	19	Household	Household Supplies	Expense	2025-02-10	Tuckborough Timber	Bywater Checking	-68.97	
113	6	2025-02	20	Food	Groceries	Expense	2025-02-11	Farmer Maggot's Farm Stand	Bywater Checking	-63.84	
114	6	2025-02	21	Insurance	Car Insurance	Expense	2025-02-12	Brandybuck Mutual	Bywater Checking	-118.00	
115	6	2025-02	22	Transportation	Car Maintenance	Expense	2025-02-12	Gamgee & Sons Garage	Bywater Checking	-158.77	
116	6	2025-02	23	Income	Rosie Paycheck	Income	2025-02-14	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
117	6	2025-02	24	Personal	Sam Fun Money	Expense	2025-02-14	Westfarthing Mail Order	Bywater Checking	-40.59	
118	6	2025-02	25	Debt	Student Loan	Expense	2025-02-15	Lembas Loan Servicing	Bywater Checking	-275.00	
119	6	2025-02	26	Subscriptions	Streaming	Expense	2025-02-16	Hobbiton Picture Stream	Bywater Checking	-17.02	
120	6	2025-02	27	Food	Eating Out	Expense	2025-02-17	Prancing Pony Takeaway	Bywater Checking	-17.74	
121	6	2025-02	28	Food	Groceries	Expense	2025-02-17	Farmer Maggot's Farm Stand	Bywater Checking	-59.41	
122	6	2025-02	29	Utilities	Electric	Expense	2025-02-18	SHIRE POWER & LIGHT	Bywater Checking	-113.92	
123	6	2025-02	30	Transportation	Fuel	Expense	2025-02-20	Shire Fuel Stop	Bywater Checking	-50.82	
124	6	2025-02	31	Food	Groceries	Expense	2025-02-20	Farmer Maggot's Farm Stand	Bywater Checking	-78.03	
125	6	2025-02	32	Food	Eating Out	Expense	2025-02-21	Prancing Pony Takeaway	Bywater Checking	-25.62	
126	6	2025-02	33	Food	Eating Out	Expense	2025-02-21	GREEN DRAGON INN 8812	Bywater Checking	-24.51	
127	6	2025-02	34	Food	Groceries	Expense	2025-02-21	BYWATER MARKET #0412	Bywater Checking	-39.90	
128	6	2025-02	35	Utilities	Water	Expense	2025-02-21	Bywater Water Works	Bywater Checking	-48.11	
129	6	2025-02	36	Food	Groceries	Expense	2025-02-23	Overhill Greengrocer	Bywater Checking	-71.83	
130	6	2025-02	37	Food	Groceries	Expense	2025-02-24	Overhill Greengrocer	Bywater Checking	-64.73	
131	6	2025-02	38	Personal	Rosie Fun Money	Expense	2025-02-24	Tea and Biscuits Cafe	Bywater Checking	-23.19	
132	6	2025-02	39	Subscriptions	Streaming	Expense	2025-02-24	Bywater Songbook	Bywater Checking	-14.98	
133	6	2025-02	40	Food	Eating Out	Expense	2025-02-26	Prancing Pony Takeaway	Bywater Checking	-28.16	
134	6	2025-02	41	Household	Household Supplies	Expense	2025-02-27	Tuckborough Timber	Bywater Checking	-41.02	
135	6	2025-02	42	Health	Medicine	Expense	2025-02-27	Healing Hands Apothecary	Bywater Checking	-54.67	
136	6	2025-02	43	Personal	Rosie Fun Money	Expense	2025-02-27	Bywater Books	Bywater Checking	-23.21	
137	6	2025-02	44	Food	Eating Out	Expense	2025-02-28	Prancing Pony Takeaway	Bywater Checking	-24.50	
138	6	2025-02	45	Income	Rosie Paycheck	Income	2025-02-28	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
139	6	2025-02	46	Income	Sam Contract Income	Income	2025-02-28	Gaffer's Garden Works	Bywater Checking	2268.04	
140	8	2026-02	2	Housing	Rent	Expense	2026-02-01	Bywater Property Co	Bywater Checking	-1525.00	
141	8	2026-02	3	Income	Sam Contract Income	Income	2026-02-01	Sackville Estates	Bywater Checking	531.87	
142	8	2026-02	4	Subscriptions	Streaming	Expense	2026-02-01	Hobbiton Picture Stream	Bywater Checking	-13.03	
143	8	2026-02	5	Food	Groceries	Expense	2026-02-02	Farmer Maggot's Farm Stand	Bywater Checking	-140.33	
144	8	2026-02	6	Food	Groceries	Expense	2026-02-02	Overhill Greengrocer	Bywater Checking	-102.06	
145	8	2026-02	7	Subscriptions	Streaming	Expense	2026-02-02	Bywater Songbook	Bywater Checking	-18.97	
146	8	2026-02	8	Transportation	Fuel	Expense	2026-02-03	Shire Fuel Stop	Bywater Checking	-33.95	
147	8	2026-02	9	Savings	Emergency Fund	Expense	2026-02-04	Green Hills Credit Union	Bywater Checking	-300.00	
148	8	2026-02	10	Transportation	Fuel	Expense	2026-02-04	Frogmorton Fuel	Bywater Checking	-21.75	
149	8	2026-02	11	Giving	Charity	Expense	2026-02-05	Bywater Parish Alms	Bywater Checking	-380.00	
150	8	2026-02	12	Personal	Rosie Fun Money	Expense	2026-02-05	Tea and Biscuits Cafe	Bywater Checking	-46.12	
151	8	2026-02	13	Income	Sam Contract Income	Income	2026-02-05	Gaffer's Garden Works	Bywater Checking	840.37	
152	8	2026-02	14	Personal	Sam Fun Money	Expense	2026-02-05	Westfarthing Mail Order	Bywater Checking	-19.72	
153	8	2026-02	15	Utilities	Internet	Expense	2026-02-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
154	8	2026-02	16	Other	Venmo Pass-Through	Income	2026-02-07	Venmo	Bywater Checking	15.14	paid back
155	8	2026-02	17	Household	Household Supplies	Expense	2026-02-08	Bywater Hardware	Bywater Checking	-25.26	
156	8	2026-02	18	Food	Groceries	Expense	2026-02-09	Overhill Greengrocer	Bywater Checking	-121.91	
157	8	2026-02	19	Food	Groceries	Expense	2026-02-09	Farmer Maggot's Farm Stand	Bywater Checking	-58.12	
158	8	2026-02	20	Household	Household Supplies	Expense	2026-02-09	Bywater Hardware	Bywater Checking	-46.07	
159	8	2026-02	21	Insurance	Renters Insurance	Expense	2026-02-09	Brandybuck Mutual	Bywater Checking	-22.00	
160	8	2026-02	22	Personal	Rosie Fun Money	Expense	2026-02-09	Tea and Biscuits Cafe	Bywater Checking	-55.24	
161	8	2026-02	23	Insurance	Car Insurance	Expense	2026-02-12	Brandybuck Mutual	Bywater Checking	-118.00	
162	8	2026-02	24	Income	Rosie Paycheck	Income	2026-02-13	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
163	8	2026-02	25	Other	Venmo Pass-Through	Expense	2026-02-13	Venmo	Bywater Checking	-15.14	dinner split
164	8	2026-02	26	Debt	Student Loan	Expense	2026-02-15	Lembas Loan Servicing	Bywater Checking	-275.00	
165	8	2026-02	27	Transportation	Fuel	Expense	2026-02-17	Frogmorton Fuel	Bywater Checking	-30.22	
166	8	2026-02	28	Food	Groceries	Expense	2026-02-17	Overhill Greengrocer	Bywater Checking	-85.08	
167	8	2026-02	29	Food	Groceries	Expense	2026-02-17	Farmer Maggot's Farm Stand	Bywater Checking	-69.46	
168	8	2026-02	30	Utilities	Electric	Expense	2026-02-18	SHIRE POWER & LIGHT	Bywater Checking	-113.72	
169	8	2026-02	31	Household	Household Supplies	Expense	2026-02-18	Bywater Hardware	Bywater Checking	-30.24	
170	8	2026-02	32	Personal	Sam Fun Money	Expense	2026-02-18	Green Dragon Inn	Bywater Checking	-48.32	
171	8	2026-02	33	Food	Eating Out	Expense	2026-02-19	Michel Delving Kitchen	Bywater Checking	-20.97	
172	8	2026-02	34	Transportation	Fuel	Expense	2026-02-19	Shire Fuel Stop	Bywater Checking	-30.56	
173	8	2026-02	35	Food	Groceries	Expense	2026-02-19	Farmer Maggot's Farm Stand	Bywater Checking	-141.75	
174	8	2026-02	36	Fun	Date Night	Expense	2026-02-20	Transfer to Holiday	Bywater Checking	-45.00	covered the toy fund
175	8	2026-02	37	Savings	Holiday	Expense	2026-02-20	Transfer from Date Night	Bywater Checking	45.00	covered the toy fund
176	8	2026-02	38	Health	Medicine	Expense	2026-02-20	Michel Delving Chemist	Bywater Checking	-50.56	
177	8	2026-02	39	Food	Eating Out	Expense	2026-02-21	GREEN DRAGON INN 8812	Bywater Checking	-28.39	
178	8	2026-02	40	Utilities	Water	Expense	2026-02-21	Bywater Water Works	Bywater Checking	-52.17	
179	8	2026-02	41	Transportation	Car Maintenance	Expense	2026-02-22	Gamgee & Sons Garage	Bywater Checking	-122.17	
180	8	2026-02	42	Food	Eating Out	Expense	2026-02-22	Michel Delving Kitchen	Bywater Checking	-30.17	
181	8	2026-02	43	Food	Eating Out	Expense	2026-02-23	Prancing Pony Takeaway	Bywater Checking	-27.68	
182	8	2026-02	44	Food	Groceries	Expense	2026-02-24	Farmer Maggot's Farm Stand	Bywater Checking	-80.80	
183	8	2026-02	45	Food	Eating Out	Expense	2026-02-25	GREEN DRAGON INN 8812	Bywater Checking	-17.74	
184	8	2026-02	46	Income	Sam Contract Income	Income	2026-02-25	Gaffer's Garden Works	Bywater Checking	957.36	
185	8	2026-02	47	Food	Eating Out	Expense	2026-02-27	Michel Delving Kitchen	Bywater Checking	-34.07	
186	8	2026-02	48	Income	Rosie Paycheck	Income	2026-02-27	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
187	8	2026-02	49	Personal	Sam Fun Money	Expense	2026-02-28	Bywater Seeds & Bulbs	Bywater Checking	-44.86	
188	10	2025-03	2	Housing	Rent	Expense	2025-03-01	Bywater Property Co	Bywater Checking	-1450.00	
189	10	2025-03	3	Personal	Rosie Fun Money	Expense	2025-03-01	Westfarthing Mail Order	Bywater Checking	-27.27	
190	10	2025-03	4	Subscriptions	Streaming	Expense	2025-03-02	Bywater Songbook	Bywater Checking	-17.68	
191	10	2025-03	5	Savings	Emergency Fund	Expense	2025-03-04	Green Hills Credit Union	Bywater Checking	-300.00	
192	10	2025-03	6	Food	Groceries	Expense	2025-03-04	Overhill Greengrocer	Bywater Checking	-56.00	
193	10	2025-03	7	Giving	Charity	Expense	2025-03-05	Bywater Parish Alms	Bywater Checking	-380.00	
194	10	2025-03	8	Food	Groceries	Expense	2025-03-05	Overhill Greengrocer	Bywater Checking	-117.22	
195	10	2025-03	9	Food	Groceries	Expense	2025-03-05	BYWATER MARKET #0412	Bywater Checking	-113.35	
196	10	2025-03	10	Health	Medicine	Expense	2025-03-05	Michel Delving Chemist	Bywater Checking	-58.50	
197	10	2025-03	11	Food	Groceries	Expense	2025-03-06	BYWATER MARKET #0412	Bywater Checking	-113.31	
198	10	2025-03	12	Utilities	Internet	Expense	2025-03-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
199	10	2025-03	13	Food	Groceries	Expense	2025-03-08	Overhill Greengrocer	Bywater Checking	-130.24	
200	10	2025-03	14	Insurance	Renters Insurance	Expense	2025-03-09	Brandybuck Mutual	Bywater Checking	-22.00	
201	10	2025-03	15	Transportation	Fuel	Expense	2025-03-10	Shire Fuel Stop	Bywater Checking	-35.71	
202	10	2025-03	16	Household	Household Supplies	Expense	2025-03-10	Tuckborough Timber	Bywater Checking	-103.64	
203	10	2025-03	17	Income	Sam Contract Income	Income	2025-03-10	Gaffer's Garden Works	Bywater Checking	1915.85	
204	10	2025-03	18	Food	Groceries	Expense	2025-03-11	Farmer Maggot's Farm Stand	Bywater Checking	-59.91	
205	10	2025-03	19	Insurance	Car Insurance	Expense	2025-03-12	Brandybuck Mutual	Bywater Checking	-118.00	
206	10	2025-03	20	Personal	Sam Fun Money	Expense	2025-03-12	Bywater Seeds & Bulbs	Bywater Checking	-66.95	
207	10	2025-03	21	Subscriptions	Streaming	Expense	2025-03-13	Hobbiton Picture Stream	Bywater Checking	-14.32	
208	10	2025-03	22	Food	Eating Out	Expense	2025-03-14	Prancing Pony Takeaway	Bywater Checking	-31.18	
209	10	2025-03	23	Income	Rosie Paycheck	Income	2025-03-14	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
210	10	2025-03	24	Personal	Rosie Fun Money	Expense	2025-03-15	Bywater Books	Bywater Checking	-46.76	
211	10	2025-03	25	Debt	Student Loan	Expense	2025-03-15	Lembas Loan Servicing	Bywater Checking	-275.00	
212	10	2025-03	26	Food	Groceries	Expense	2025-03-17	Farmer Maggot's Farm Stand	Bywater Checking	-56.00	
213	10	2025-03	27	Other	Venmo Pass-Through	Expense	2025-03-17	Venmo	Bywater Checking	-23.36	dinner split
214	10	2025-03	28	Utilities	Electric	Expense	2025-03-18	SHIRE POWER & LIGHT	Bywater Checking	-100.40	
215	10	2025-03	29	Food	Groceries	Expense	2025-03-18	Overhill Greengrocer	Bywater Checking	-67.72	
216	10	2025-03	30	Food	Eating Out	Expense	2025-03-19	Michel Delving Kitchen	Bywater Checking	-22.01	
217	10	2025-03	31	Food	Eating Out	Expense	2025-03-19	Michel Delving Kitchen	Bywater Checking	-19.74	
218	10	2025-03	32	Personal	Sam Fun Money	Expense	2025-03-19	Westfarthing Mail Order	Bywater Checking	-63.59	
219	10	2025-03	33	Food	Eating Out	Expense	2025-03-20	Prancing Pony Takeaway	Bywater Checking	-40.36	
220	10	2025-03	34	Utilities	Water	Expense	2025-03-21	Bywater Water Works	Bywater Checking	-43.14	
221	10	2025-03	35	Transportation	Fuel	Expense	2025-03-22	Shire Fuel Stop	Bywater Checking	-29.83	
222	10	2025-03	36	Food	Eating Out	Expense	2025-03-23	Prancing Pony Takeaway	Bywater Checking	-22.93	
223	10	2025-03	37	Food	Groceries	Expense	2025-03-23	BYWATER MARKET #0412	Bywater Checking	-97.68	
224	10	2025-03	38	Transportation	Fuel	Expense	2025-03-24	Frogmorton Fuel	Bywater Checking	-31.93	
225	10	2025-03	39	Transportation	Car Maintenance	Expense	2025-03-26	Gamgee & Sons Garage	Bywater Checking	-136.64	
226	10	2025-03	40	Transportation	Fuel	Expense	2025-03-27	Frogmorton Fuel	Bywater Checking	-39.91	
227	10	2025-03	41	Transportation	Fuel	Expense	2025-03-27	Shire Fuel Stop	Bywater Checking	-26.50	
228	10	2025-03	42	Personal	Rosie Fun Money	Expense	2025-03-27	Westfarthing Mail Order	Bywater Checking	-51.76	
229	10	2025-03	43	Income	Rosie Paycheck	Income	2025-03-28	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
230	10	2025-03	44	Other	Venmo Pass-Through	Income	2025-03-28	Venmo	Bywater Checking	23.36	paid back
231	12	2026-03	2	Housing	Rent	Expense	2026-03-01	Bywater Property Co	Bywater Checking	-1525.00	
232	12	2026-03	3	Income	Sam Contract Income	Income	2026-03-03	Gaffer's Garden Works	Bywater Checking	1445.55	
233	12	2026-03	4	Savings	Emergency Fund	Expense	2026-03-04	Green Hills Credit Union	Bywater Checking	-300.00	
234	12	2026-03	5	Transportation	Fuel	Expense	2026-03-04	Shire Fuel Stop	Bywater Checking	-54.97	
235	12	2026-03	6	Other	Venmo Pass-Through	Expense	2026-03-04	Venmo	Bywater Checking	-51.51	dinner split
236	12	2026-03	7	Giving	Charity	Expense	2026-03-05	Bywater Parish Alms	Bywater Checking	-380.00	
237	12	2026-03	8	Utilities	Internet	Expense	2026-03-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
238	12	2026-03	9	Personal	Rosie Fun Money	Expense	2026-03-06	Westfarthing Mail Order	Bywater Checking	-57.86	
239	12	2026-03	10	Food	Eating Out	Expense	2026-03-09	Michel Delving Kitchen	Bywater Checking	-58.62	
240	12	2026-03	11	Health	Medicine	Expense	2026-03-09	Healing Hands Apothecary	Bywater Checking	-49.60	
241	12	2026-03	12	Insurance	Renters Insurance	Expense	2026-03-09	Brandybuck Mutual	Bywater Checking	-22.00	
242	12	2026-03	13	Income	Sam Contract Income	Income	2026-03-09	Sackville Estates	Bywater Checking	674.60	
243	12	2026-03	14	Subscriptions	Streaming	Expense	2026-03-10	Bywater Songbook	Bywater Checking	-14.86	
244	12	2026-03	15	Personal	Rosie Fun Money	Expense	2026-03-11	Tea and Biscuits Cafe	Bywater Checking	-35.23	
245	12	2026-03	16	Insurance	Car Insurance	Expense	2026-03-12	Brandybuck Mutual	Bywater Checking	-118.00	
246	12	2026-03	17	Household	Household Supplies	Expense	2026-03-12	Tuckborough Timber	Bywater Checking	-38.26	
247	12	2026-03	18	Food	Groceries	Expense	2026-03-13	Farmer Maggot's Farm Stand	Bywater Checking	-76.65	
248	12	2026-03	19	Household	Household Supplies	Expense	2026-03-13	Michel Delving Emporium	Bywater Checking	-45.36	
249	12	2026-03	20	Income	Rosie Paycheck	Income	2026-03-13	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
250	12	2026-03	21	Personal	Sam Fun Money	Expense	2026-03-13	Westfarthing Mail Order	Bywater Checking	-36.04	
251	12	2026-03	22	Transportation	Car Maintenance	Expense	2026-03-15	Gamgee & Sons Garage	Bywater Checking	-159.52	
252	12	2026-03	23	Food	Groceries	Expense	2026-03-15	Farmer Maggot's Farm Stand	Bywater Checking	-63.19	
253	12	2026-03	24	Debt	Student Loan	Expense	2026-03-15	Lembas Loan Servicing	Bywater Checking	-275.00	
254	12	2026-03	25	Food	Groceries	Expense	2026-03-16	Overhill Greengrocer	Bywater Checking	-81.38	
255	12	2026-03	26	Food	Eating Out	Expense	2026-03-17	Prancing Pony Takeaway	Bywater Checking	-52.66	
256	12	2026-03	27	Food	Eating Out	Expense	2026-03-17	Prancing Pony Takeaway	Bywater Checking	-49.05	
257	12	2026-03	28	Personal	Sam Fun Money	Expense	2026-03-17	Westfarthing Mail Order	Bywater Checking	-69.32	
258	12	2026-03	29	Other	Venmo Pass-Through	Income	2026-03-17	Venmo	Bywater Checking	51.51	paid back
259	12	2026-03	30	Utilities	Electric	Expense	2026-03-18	SHIRE POWER & LIGHT	Bywater Checking	-89.02	
260	12	2026-03	31	Food	Groceries	Expense	2026-03-18	Farmer Maggot's Farm Stand	Bywater Checking	-93.82	
261	12	2026-03	32	Food	Groceries	Expense	2026-03-19	Farmer Maggot's Farm Stand	Bywater Checking	-69.89	
262	12	2026-03	33	Fun	Date Night	Expense	2026-03-20	Green Dragon Inn	Bywater Checking	-116.19	
263	12	2026-03	34	Food	Groceries	Expense	2026-03-20	Farmer Maggot's Farm Stand	Bywater Checking	-85.21	
264	12	2026-03	35	Subscriptions	Streaming	Expense	2026-03-20	Hobbiton Picture Stream	Bywater Checking	-17.14	
265	12	2026-03	36	Utilities	Water	Expense	2026-03-21	Bywater Water Works	Bywater Checking	-47.00	
266	12	2026-03	37	Food	Groceries	Expense	2026-03-24	Farmer Maggot's Farm Stand	Bywater Checking	-42.12	
267	12	2026-03	38	Food	Groceries	Expense	2026-03-24	BYWATER MARKET #0412	Bywater Checking	-39.25	
268	12	2026-03	39	Transportation	Fuel	Expense	2026-03-25	Frogmorton Fuel	Bywater Checking	-25.09	
269	12	2026-03	40	Food	Eating Out	Expense	2026-03-26	Michel Delving Kitchen	Bywater Checking	-54.44	
270	12	2026-03	41	Food	Groceries	Expense	2026-03-26	Overhill Greengrocer	Bywater Checking	-44.99	
271	12	2026-03	42	Food	Groceries	Expense	2026-03-27	Overhill Greengrocer	Bywater Checking	-90.95	
272	12	2026-03	43	Income	Rosie Paycheck	Income	2026-03-27	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
273	12	2026-03	44	Transportation	Fuel	Expense	2026-03-28	Shire Fuel Stop	Bywater Checking	-35.27	
274	12	2026-03	45	Food	Groceries	Expense	2026-03-28	Farmer Maggot's Farm Stand	Bywater Checking	-84.25	
275	14	2025-04	2	Food	Eating Out	Expense	2025-04-01	Michel Delving Kitchen	Bywater Checking	-25.43	
276	14	2025-04	3	Food	Eating Out	Expense	2025-04-01	Michel Delving Kitchen	Bywater Checking	-15.70	
277	14	2025-04	4	Housing	Rent	Expense	2025-04-01	Bywater Property Co	Bywater Checking	-1450.00	
278	14	2025-04	5	Personal	Rosie Fun Money	Expense	2025-04-01	Tea and Biscuits Cafe	Bywater Checking	-41.86	
279	14	2025-04	6	Food	Groceries	Expense	2025-04-03	Overhill Greengrocer	Bywater Checking	-70.08	
280	14	2025-04	7	Savings	Emergency Fund	Expense	2025-04-04	Green Hills Credit Union	Bywater Checking	-300.00	
281	14	2025-04	8	Food	Eating Out	Expense	2025-04-05	Michel Delving Kitchen	Bywater Checking	-31.79	
282	14	2025-04	9	Health	Medicine	Expense	2025-04-05	Michel Delving Chemist	Bywater Checking	-50.18	
283	14	2025-04	10	Personal	Sam Fun Money	Expense	2025-04-05	Bywater Seeds & Bulbs	Bywater Checking	-24.34	
284	14	2025-04	11	Food	Groceries	Expense	2025-04-06	BYWATER MARKET #0412	Bywater Checking	-79.22	
285	14	2025-04	12	Utilities	Internet	Expense	2025-04-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
286	14	2025-04	13	Other	Venmo Pass-Through	Income	2025-04-06	Venmo	Bywater Checking	44.88	paid back
287	14	2025-04	14	Food	Eating Out	Expense	2025-04-07	Prancing Pony Takeaway	Bywater Checking	-17.57	
288	14	2025-04	15	Food	Groceries	Expense	2025-04-07	BYWATER MARKET #0412	Bywater Checking	-77.23	
289	14	2025-04	16	Household	Household Supplies	Expense	2025-04-08	Michel Delving Emporium	Bywater Checking	-43.36	
290	14	2025-04	17	Insurance	Renters Insurance	Expense	2025-04-09	Brandybuck Mutual	Bywater Checking	-22.00	
291	14	2025-04	18	Personal	Rosie Fun Money	Expense	2025-04-09	Bywater Books	Bywater Checking	-39.73	
292	14	2025-04	19	Subscriptions	Streaming	Expense	2025-04-09	Hobbiton Picture Stream	Bywater Checking	-20.99	
293	14	2025-04	20	Food	Eating Out	Expense	2025-04-10	Michel Delving Kitchen	Bywater Checking	-34.80	
294	14	2025-04	21	Food	Eating Out	Expense	2025-04-11	GREEN DRAGON INN 8812	Bywater Checking	-14.96	
295	14	2025-04	22	Income	Rosie Paycheck	Income	2025-04-11	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
296	14	2025-04	23	Insurance	Car Insurance	Expense	2025-04-12	Brandybuck Mutual	Bywater Checking	-118.00	
297	14	2025-04	24	Food	Groceries	Expense	2025-04-13	BYWATER MARKET #0412	Bywater Checking	-46.72	
298	14	2025-04	25	Giving	Charity	Expense	2025-04-14	Bywater Parish Alms	Bywater Checking	-186.81	
299	14	2025-04	26	Transportation	Fuel	Expense	2025-04-14	Frogmorton Fuel	Bywater Checking	-26.34	
300	14	2025-04	27	Subscriptions	Streaming	Expense	2025-04-14	Bywater Songbook	Bywater Checking	-11.01	
301	14	2025-04	28	Debt	Student Loan	Expense	2025-04-15	Lembas Loan Servicing	Bywater Checking	-275.00	
302	14	2025-04	29	Household	Household Supplies	Expense	2025-04-16	Tuckborough Timber	Bywater Checking	-28.24	
303	14	2025-04	30	Transportation	Fuel	Expense	2025-04-17	Frogmorton Fuel	Bywater Checking	-19.45	
304	14	2025-04	31	Food	Groceries	Expense	2025-04-17	BYWATER MARKET #0412	Bywater Checking	-83.28	
305	14	2025-04	32	Utilities	Electric	Expense	2025-04-18	SHIRE POWER & LIGHT	Bywater Checking	-92.71	
306	14	2025-04	33	Food	Groceries	Expense	2025-04-18	Overhill Greengrocer	Bywater Checking	-63.99	
307	14	2025-04	34	Income	Sam Contract Income	Income	2025-04-19	Sackville Estates	Bywater Checking	2072.61	
308	14	2025-04	35	Other	Venmo Pass-Through	Expense	2025-04-21	Venmo	Bywater Checking	-44.88	dinner split
309	14	2025-04	36	Utilities	Water	Expense	2025-04-21	Bywater Water Works	Bywater Checking	-50.56	
310	14	2025-04	37	Food	Groceries	Expense	2025-04-23	Overhill Greengrocer	Bywater Checking	-86.33	
311	14	2025-04	38	Household	Household Supplies	Expense	2025-04-23	Michel Delving Emporium	Bywater Checking	-21.43	
312	14	2025-04	39	Giving	Charity	Expense	2025-04-24	Bywater Parish Alms	Bywater Checking	-193.19	
313	14	2025-04	40	Food	Groceries	Expense	2025-04-25	Farmer Maggot's Farm Stand	Bywater Checking	-71.10	
314	14	2025-04	41	Income	Rosie Paycheck	Income	2025-04-25	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
315	14	2025-04	42	Personal	Sam Fun Money	Expense	2025-04-25	Bywater Seeds & Bulbs	Bywater Checking	-27.45	
316	14	2025-04	43	Food	Groceries	Expense	2025-04-26	Overhill Greengrocer	Bywater Checking	-63.99	
317	14	2025-04	44	Personal	Rosie Fun Money	Expense	2025-04-26	Westfarthing Mail Order	Bywater Checking	-51.80	
318	14	2025-04	45	Transportation	Car Maintenance	Expense	2025-04-27	Gamgee & Sons Garage	Bywater Checking	-169.96	
319	14	2025-04	46	Personal	Sam Fun Money	Expense	2025-04-27	Green Dragon Inn	Bywater Checking	-47.17	
320	14	2025-04	47	Transportation	Fuel	Expense	2025-04-28	Frogmorton Fuel	Bywater Checking	-40.58	
321	14	2025-04	48	Transportation	Fuel	Expense	2025-04-28	Frogmorton Fuel	Bywater Checking	-25.90	
322	14	2025-04	49	Personal	Sam Fun Money	Expense	2025-04-28	Green Dragon Inn	Bywater Checking	-26.93	
323	16	2026-04	2	Giving	Charity	Expense	2026-04-01	Bywater Parish Alms	Bywater Checking	-243.20	
324	16	2026-04	3	Transportation	Fuel	Expense	2026-04-01	Shire Fuel Stop	Bywater Checking	-27.42	
325	16	2026-04	4	Housing	Rent	Expense	2026-04-01	Bywater Property Co	Bywater Checking	-1525.00	
326	16	2026-04	5	Personal	Rosie Fun Money	Expense	2026-04-01	Westfarthing Mail Order	Bywater Checking	-21.41	
327	16	2026-04	6	Food	Groceries	Expense	2026-04-02	Farmer Maggot's Farm Stand	Bywater Checking	-89.27	
328	16	2026-04	7	Food	Eating Out	Expense	2026-04-03	Prancing Pony Takeaway	Bywater Checking	-19.73	
329	16	2026-04	8	Food	Eating Out	Expense	2026-04-03	Michel Delving Kitchen	Bywater Checking	-16.88	
330	16	2026-04	9	Personal	Sam Fun Money	Expense	2026-04-03	Green Dragon Inn	Bywater Checking	-32.23	
331	16	2026-04	10	Savings	Emergency Fund	Expense	2026-04-04	Green Hills Credit Union	Bywater Checking	-300.00	
332	16	2026-04	11	Food	Groceries	Expense	2026-04-05	BYWATER MARKET #0412	Bywater Checking	-77.00	
333	16	2026-04	12	Household	Household Supplies	Expense	2026-04-05	Bywater Hardware	Bywater Checking	-33.94	
334	16	2026-04	13	Other	Venmo Pass-Through	Expense	2026-04-05	Venmo	Bywater Checking	-54.96	dinner split
335	16	2026-04	14	Utilities	Internet	Expense	2026-04-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
336	16	2026-04	15	Food	Groceries	Expense	2026-04-07	BYWATER MARKET #0412	Bywater Checking	-107.17	
337	16	2026-04	16	Transportation	Fuel	Expense	2026-04-08	Shire Fuel Stop	Bywater Checking	-30.82	
338	16	2026-04	17	Income	Sam Contract Income	Income	2026-04-08	Gaffer's Garden Works	Bywater Checking	741.61	
339	16	2026-04	18	Other	Venmo Pass-Through	Income	2026-04-08	Venmo	Bywater Checking	54.96	paid back
340	16	2026-04	19	Insurance	Renters Insurance	Expense	2026-04-09	Brandybuck Mutual	Bywater Checking	-22.00	
341	16	2026-04	20	Personal	Rosie Fun Money	Expense	2026-04-09	Bywater Books	Bywater Checking	-38.03	
342	16	2026-04	21	Health	Medicine	Expense	2026-04-10	Healing Hands Apothecary	Bywater Checking	-47.28	
343	16	2026-04	22	Income	Rosie Paycheck	Income	2026-04-10	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
344	16	2026-04	23	Transportation	Car Maintenance	Expense	2026-04-11	Gamgee & Sons Garage	Bywater Checking	-117.68	
345	16	2026-04	24	Insurance	Car Insurance	Expense	2026-04-12	Brandybuck Mutual	Bywater Checking	-118.00	
346	16	2026-04	25	Food	Eating Out	Expense	2026-04-12	Prancing Pony Takeaway	Bywater Checking	-27.21	
347	16	2026-04	26	Food	Groceries	Expense	2026-04-14	Farmer Maggot's Farm Stand	Bywater Checking	-70.30	
348	16	2026-04	27	Food	Groceries	Expense	2026-04-15	Farmer Maggot's Farm Stand	Bywater Checking	-107.13	
349	16	2026-04	28	Personal	Sam Fun Money	Expense	2026-04-15	Green Dragon Inn	Bywater Checking	-24.27	
350	16	2026-04	29	Debt	Student Loan	Expense	2026-04-15	Lembas Loan Servicing	Bywater Checking	-275.00	
351	16	2026-04	30	Food	Groceries	Expense	2026-04-16	Farmer Maggot's Farm Stand	Bywater Checking	-54.68	
352	16	2026-04	31	Household	Household Supplies	Expense	2026-04-16	Tuckborough Timber	Bywater Checking	-71.68	
353	16	2026-04	32	Utilities	Electric	Expense	2026-04-18	SHIRE POWER & LIGHT	Bywater Checking	-100.41	
354	16	2026-04	33	Subscriptions	Streaming	Expense	2026-04-18	Hobbiton Picture Stream	Bywater Checking	-10.58	
355	16	2026-04	34	Giving	Charity	Expense	2026-04-19	Bywater Parish Alms	Bywater Checking	-136.80	
356	16	2026-04	35	Food	Groceries	Expense	2026-04-19	Overhill Greengrocer	Bywater Checking	-84.81	
357	16	2026-04	36	Fun	Date Night	Expense	2026-04-20	Green Dragon Inn	Bywater Checking	-90.56	
358	16	2026-04	37	Income	Sam Contract Income	Income	2026-04-20	Gaffer's Garden Works	Bywater Checking	752.35	
359	16	2026-04	38	Personal	Rosie Fun Money	Expense	2026-04-21	Westfarthing Mail Order	Bywater Checking	-24.46	
360	16	2026-04	39	Personal	Sam Fun Money	Expense	2026-04-21	Bywater Seeds & Bulbs	Bywater Checking	-39.80	
361	16	2026-04	40	Utilities	Water	Expense	2026-04-21	Bywater Water Works	Bywater Checking	-47.29	
362	16	2026-04	41	Income	Sam Contract Income	Income	2026-04-22	Sackville Estates	Bywater Checking	720.10	
363	16	2026-04	42	Food	Eating Out	Expense	2026-04-23	GREEN DRAGON INN 8812	Bywater Checking	-23.76	
364	16	2026-04	43	Transportation	Fuel	Expense	2026-04-24	Frogmorton Fuel	Bywater Checking	-20.65	
365	16	2026-04	44	Food	Groceries	Expense	2026-04-24	Farmer Maggot's Farm Stand	Bywater Checking	-61.37	
366	16	2026-04	45	Income	Rosie Paycheck	Income	2026-04-24	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
367	16	2026-04	46	Food	Eating Out	Expense	2026-04-25	Prancing Pony Takeaway	Bywater Checking	-25.64	
368	16	2026-04	47	Subscriptions	Streaming	Expense	2026-04-25	Bywater Songbook	Bywater Checking	-21.42	
369	16	2026-04	48	Food	Eating Out	Expense	2026-04-26	GREEN DRAGON INN 8812	Bywater Checking	-12.51	
370	16	2026-04	49	Transportation	Fuel	Expense	2026-04-27	Shire Fuel Stop	Bywater Checking	-27.76	
371	16	2026-04	50	Food	Groceries	Expense	2026-04-27	BYWATER MARKET #0412	Bywater Checking	-91.50	
372	16	2026-04	51	Transportation	Fuel	Expense	2026-04-28	Frogmorton Fuel	Bywater Checking	-16.24	
373	16	2026-04	52	Personal	Rosie Fun Money	Expense	2026-04-28	Bywater Books	Bywater Checking	-32.33	
374	18	2025-05	2	Food	Groceries	Expense	2025-05-01	BYWATER MARKET #0412	Bywater Checking	-68.84	
375	18	2025-05	3	Housing	Rent	Expense	2025-05-01	Bywater Property Co	Bywater Checking	-1450.00	
376	18	2025-05	4	Food	Eating Out	Expense	2025-05-02	Michel Delving Kitchen	Bywater Checking	-41.41	
377	18	2025-05	5	Food	Groceries	Expense	2025-05-03	BYWATER MARKET #0412	Bywater Checking	-76.32	
378	18	2025-05	6	Household	Household Supplies	Expense	2025-05-03	Michel Delving Emporium	Bywater Checking	-21.40	
379	18	2025-05	7	Savings	Emergency Fund	Expense	2025-05-04	Green Hills Credit Union	Bywater Checking	-300.00	
380	18	2025-05	8	Giving	Charity	Expense	2025-05-05	Bywater Parish Alms	Bywater Checking	-380.00	
381	18	2025-05	9	Transportation	Fuel	Expense	2025-05-06	Frogmorton Fuel	Bywater Checking	-26.32	
382	18	2025-05	10	Utilities	Internet	Expense	2025-05-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
383	18	2025-05	11	Personal	Rosie Fun Money	Expense	2025-05-07	Tea and Biscuits Cafe	Bywater Checking	-53.44	
384	18	2025-05	12	Subscriptions	Streaming	Expense	2025-05-07	Hobbiton Picture Stream	Bywater Checking	-13.07	
385	18	2025-05	13	Food	Groceries	Expense	2025-05-08	Overhill Greengrocer	Bywater Checking	-118.22	
386	18	2025-05	14	Health	Medicine	Expense	2025-05-08	Michel Delving Chemist	Bywater Checking	-31.02	
387	18	2025-05	15	Personal	Rosie Fun Money	Expense	2025-05-08	Bywater Books	Bywater Checking	-42.18	
388	18	2025-05	16	Income	Sam Contract Income	Income	2025-05-08	Sackville Estates	Bywater Checking	688.96	
389	18	2025-05	17	Health	Medicine	Expense	2025-05-09	Healing Hands Apothecary	Bywater Checking	-25.84	
390	18	2025-05	18	Insurance	Renters Insurance	Expense	2025-05-09	Brandybuck Mutual	Bywater Checking	-22.00	
391	18	2025-05	19	Income	Rosie Paycheck	Income	2025-05-09	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
392	18	2025-05	20	Personal	Sam Fun Money	Expense	2025-05-10	Westfarthing Mail Order	Bywater Checking	-70.31	
393	18	2025-05	21	Transportation	Fuel	Expense	2025-05-11	Shire Fuel Stop	Bywater Checking	-34.61	
394	18	2025-05	22	Food	Groceries	Expense	2025-05-11	Farmer Maggot's Farm Stand	Bywater Checking	-101.76	
395	18	2025-05	23	Food	Groceries	Expense	2025-05-11	Farmer Maggot's Farm Stand	Bywater Checking	-70.33	
396	18	2025-05	24	Income	Sam Contract Income	Income	2025-05-11	Gaffer's Garden Works	Bywater Checking	413.36	
397	18	2025-05	25	Insurance	Car Insurance	Expense	2025-05-12	Brandybuck Mutual	Bywater Checking	-118.00	
398	18	2025-05	26	Food	Groceries	Expense	2025-05-13	Overhill Greengrocer	Bywater Checking	-64.35	
399	18	2025-05	27	Household	Household Supplies	Expense	2025-05-13	Michel Delving Emporium	Bywater Checking	-25.15	
400	18	2025-05	28	Fun	Date Night	Expense	2025-05-15	Hobbiton Picture House	Bywater Checking	-100.74	
401	18	2025-05	29	Debt	Student Loan	Expense	2025-05-15	Lembas Loan Servicing	Bywater Checking	-275.00	
402	18	2025-05	30	Food	Groceries	Expense	2025-05-16	Overhill Greengrocer	Bywater Checking	-67.34	
403	18	2025-05	31	Subscriptions	Streaming	Expense	2025-05-16	Bywater Songbook	Bywater Checking	-18.93	
404	18	2025-05	32	Personal	Sam Fun Money	Expense	2025-05-17	Bywater Seeds & Bulbs	Bywater Checking	-59.72	
405	18	2025-05	33	Utilities	Electric	Expense	2025-05-18	SHIRE POWER & LIGHT	Bywater Checking	-111.51	
406	18	2025-05	34	Household	Household Supplies	Expense	2025-05-18	Michel Delving Emporium	Bywater Checking	-15.53	
407	18	2025-05	35	Income	Sam Contract Income	Income	2025-05-18	Gaffer's Garden Works	Bywater Checking	558.80	
408	18	2025-05	36	Transportation	Fuel	Expense	2025-05-19	Shire Fuel Stop	Bywater Checking	-32.81	
409	18	2025-05	37	Transportation	Fuel	Expense	2025-05-19	Frogmorton Fuel	Bywater Checking	-25.24	
468	20	2026-05	50	Transportation	Fuel	Expense	2026-05-28	Frogmorton Fuel	Bywater Checking	-44.90	
410	18	2025-05	38	Fun	Date Night	Expense	2025-05-20	Transfer to Holiday	Bywater Checking	-40.00	covered the toy fund
411	18	2025-05	39	Transportation	Fuel	Expense	2025-05-20	Frogmorton Fuel	Bywater Checking	-29.59	
412	18	2025-05	40	Food	Groceries	Expense	2025-05-20	BYWATER MARKET #0412	Bywater Checking	-85.30	
413	18	2025-05	41	Savings	Holiday	Expense	2025-05-20	Transfer from Date Night	Bywater Checking	40.00	covered the toy fund
414	18	2025-05	42	Utilities	Water	Expense	2025-05-21	Bywater Water Works	Bywater Checking	-44.86	
415	18	2025-05	43	Food	Eating Out	Expense	2025-05-22	Michel Delving Kitchen	Bywater Checking	-66.23	
416	18	2025-05	44	Income	Rosie Paycheck	Income	2025-05-23	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
417	18	2025-05	45	Transportation	Car Maintenance	Expense	2025-05-24	Gamgee & Sons Garage	Bywater Checking	-126.38	
418	18	2025-05	46	Food	Eating Out	Expense	2025-05-26	Michel Delving Kitchen	Bywater Checking	-57.95	
419	18	2025-05	47	Food	Groceries	Expense	2025-05-26	Farmer Maggot's Farm Stand	Bywater Checking	-112.28	
420	20	2026-05	2	Housing	Rent	Expense	2026-05-01	Bywater Property Co	Bywater Checking	-1525.00	
421	20	2026-05	3	Personal	Rosie Fun Money	Expense	2026-05-01	Tea and Biscuits Cafe	Bywater Checking	-36.44	
422	20	2026-05	4	Income	Sam Contract Income	Income	2026-05-01	Gaffer's Garden Works	Bywater Checking	588.01	
423	20	2026-05	5	Household	Household Supplies	Expense	2026-05-02	Michel Delving Emporium	Bywater Checking	-39.13	
424	20	2026-05	6	Fun	Date Night	Expense	2026-05-03	Green Dragon Inn	Bywater Checking	-48.46	
425	20	2026-05	7	Savings	Emergency Fund	Expense	2026-05-04	Green Hills Credit Union	Bywater Checking	-300.00	
426	20	2026-05	8	Food	Groceries	Expense	2026-05-04	Farmer Maggot's Farm Stand	Bywater Checking	-80.68	
427	20	2026-05	9	Food	Eating Out	Expense	2026-05-05	Michel Delving Kitchen	Bywater Checking	-38.29	
428	20	2026-05	10	Personal	Rosie Fun Money	Expense	2026-05-05	Tea and Biscuits Cafe	Bywater Checking	-45.02	
429	20	2026-05	11	Subscriptions	Streaming	Expense	2026-05-05	Hobbiton Picture Stream	Bywater Checking	-19.28	
430	20	2026-05	12	Transportation	Fuel	Expense	2026-05-06	Shire Fuel Stop	Bywater Checking	-52.52	
431	20	2026-05	13	Food	Groceries	Expense	2026-05-06	Farmer Maggot's Farm Stand	Bywater Checking	-61.47	
432	20	2026-05	14	Utilities	Internet	Expense	2026-05-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
433	20	2026-05	15	Giving	Charity	Expense	2026-05-07	Bywater Parish Alms	Bywater Checking	-200.44	
434	20	2026-05	16	Income	Rosie Paycheck	Income	2026-05-08	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
435	20	2026-05	17	Insurance	Renters Insurance	Expense	2026-05-09	Brandybuck Mutual	Bywater Checking	-22.00	
436	20	2026-05	18	Fun	Date Night	Expense	2026-05-10	Hobbiton Picture House	Bywater Checking	-33.66	
437	20	2026-05	19	Subscriptions	Streaming	Expense	2026-05-10	Bywater Songbook	Bywater Checking	-12.72	
438	20	2026-05	20	Food	Eating Out	Expense	2026-05-11	Prancing Pony Takeaway	Bywater Checking	-37.07	
439	20	2026-05	21	Insurance	Car Insurance	Expense	2026-05-12	Brandybuck Mutual	Bywater Checking	-118.00	
440	20	2026-05	22	Household	Household Supplies	Expense	2026-05-12	Bywater Hardware	Bywater Checking	-29.45	
441	20	2026-05	23	Health	Medicine	Expense	2026-05-12	Healing Hands Apothecary	Bywater Checking	-37.48	
442	20	2026-05	24	Personal	Sam Fun Money	Expense	2026-05-13	Bywater Seeds & Bulbs	Bywater Checking	-59.61	
443	20	2026-05	25	Health	Medicine	Expense	2026-05-14	Healing Hands Apothecary	Bywater Checking	-33.21	
444	20	2026-05	26	Personal	Sam Fun Money	Expense	2026-05-14	Westfarthing Mail Order	Bywater Checking	-49.69	
445	20	2026-05	27	Food	Groceries	Expense	2026-05-15	BYWATER MARKET #0412	Bywater Checking	-113.98	
446	20	2026-05	28	Food	Groceries	Expense	2026-05-15	BYWATER MARKET #0412	Bywater Checking	-103.73	
447	20	2026-05	29	Debt	Student Loan	Expense	2026-05-15	Lembas Loan Servicing	Bywater Checking	-275.00	
448	20	2026-05	30	Food	Groceries	Expense	2026-05-16	BYWATER MARKET #0412	Bywater Checking	-114.03	
449	20	2026-05	31	Food	Groceries	Expense	2026-05-17	BYWATER MARKET #0412	Bywater Checking	-57.63	
450	20	2026-05	32	Utilities	Electric	Expense	2026-05-18	SHIRE POWER & LIGHT	Bywater Checking	-91.93	
451	20	2026-05	33	Food	Groceries	Expense	2026-05-18	Farmer Maggot's Farm Stand	Bywater Checking	-69.15	
452	20	2026-05	34	Fun	Date Night	Expense	2026-05-20	Transfer to Holiday	Bywater Checking	-50.00	covered the toy fund
453	20	2026-05	35	Food	Groceries	Expense	2026-05-20	Farmer Maggot's Farm Stand	Bywater Checking	-55.07	
454	20	2026-05	36	Savings	Holiday	Expense	2026-05-20	Transfer from Date Night	Bywater Checking	50.00	covered the toy fund
455	20	2026-05	37	Income	Sam Contract Income	Income	2026-05-20	Sackville Estates	Bywater Checking	600.54	
456	20	2026-05	38	Transportation	Car Maintenance	Expense	2026-05-21	Gamgee & Sons Garage	Bywater Checking	-67.34	
457	20	2026-05	39	Food	Eating Out	Expense	2026-05-21	GREEN DRAGON INN 8812	Bywater Checking	-37.87	
458	20	2026-05	40	Transportation	Fuel	Expense	2026-05-21	Shire Fuel Stop	Bywater Checking	-43.93	
459	20	2026-05	41	Utilities	Water	Expense	2026-05-21	Bywater Water Works	Bywater Checking	-44.30	
460	20	2026-05	42	Giving	Charity	Expense	2026-05-22	Bywater Parish Alms	Bywater Checking	-179.56	
461	20	2026-05	43	Income	Rosie Paycheck	Income	2026-05-22	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
462	20	2026-05	44	Food	Groceries	Expense	2026-05-24	Farmer Maggot's Farm Stand	Bywater Checking	-57.63	
463	20	2026-05	45	Food	Eating Out	Expense	2026-05-25	Michel Delving Kitchen	Bywater Checking	-37.03	
464	20	2026-05	46	Food	Eating Out	Expense	2026-05-25	Prancing Pony Takeaway	Bywater Checking	-34.50	
465	20	2026-05	47	Household	Household Supplies	Expense	2026-05-26	Michel Delving Emporium	Bywater Checking	-25.51	
466	20	2026-05	48	Personal	Rosie Fun Money	Expense	2026-05-26	Tea and Biscuits Cafe	Bywater Checking	-45.04	
467	20	2026-05	49	Food	Eating Out	Expense	2026-05-27	GREEN DRAGON INN 8812	Bywater Checking	-22.72	
469	20	2026-05	51	Income	Sam Contract Income	Income	2026-05-28	Gaffer's Garden Works	Bywater Checking	900.79	
470	22	2025-06	2	Fun	Date Night	Expense	2025-06-01	Green Dragon Inn	Bywater Checking	-41.49	
471	22	2025-06	3	Food	Groceries	Expense	2025-06-01	Overhill Greengrocer	Bywater Checking	-80.27	
472	22	2025-06	4	Health	Medicine	Expense	2025-06-01	Healing Hands Apothecary	Bywater Checking	-14.34	
473	22	2025-06	5	Housing	Rent	Expense	2025-06-01	Bywater Property Co	Bywater Checking	-1450.00	
474	22	2025-06	6	Income	Sam Contract Income	Income	2025-06-01	Sackville Estates	Bywater Checking	1216.43	
475	22	2025-06	7	Personal	Sam Fun Money	Expense	2025-06-01	Bywater Seeds & Bulbs	Bywater Checking	-22.67	
476	22	2025-06	8	Food	Groceries	Expense	2025-06-02	Overhill Greengrocer	Bywater Checking	-46.99	
477	22	2025-06	9	Personal	Sam Fun Money	Expense	2025-06-02	Bywater Seeds & Bulbs	Bywater Checking	-34.21	
478	22	2025-06	10	Food	Eating Out	Expense	2025-06-03	Michel Delving Kitchen	Bywater Checking	-50.42	
479	22	2025-06	11	Food	Groceries	Expense	2025-06-03	Farmer Maggot's Farm Stand	Bywater Checking	-72.10	
480	22	2025-06	12	Food	Groceries	Expense	2025-06-03	Farmer Maggot's Farm Stand	Bywater Checking	-35.64	
481	22	2025-06	13	Savings	Emergency Fund	Expense	2025-06-04	Green Hills Credit Union	Bywater Checking	-300.00	
482	22	2025-06	14	Giving	Charity	Expense	2025-06-05	Bywater Parish Alms	Bywater Checking	-380.00	
483	22	2025-06	15	Food	Eating Out	Expense	2025-06-06	Michel Delving Kitchen	Bywater Checking	-28.23	
484	22	2025-06	16	Utilities	Internet	Expense	2025-06-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
485	22	2025-06	17	Income	Rosie Paycheck	Income	2025-06-06	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
486	22	2025-06	18	Transportation	Fuel	Expense	2025-06-08	Frogmorton Fuel	Bywater Checking	-20.37	
487	22	2025-06	19	Food	Groceries	Expense	2025-06-08	Farmer Maggot's Farm Stand	Bywater Checking	-57.52	
488	22	2025-06	20	Subscriptions	Streaming	Expense	2025-06-08	Bywater Songbook	Bywater Checking	-19.05	
489	22	2025-06	21	Insurance	Renters Insurance	Expense	2025-06-09	Brandybuck Mutual	Bywater Checking	-22.00	
490	22	2025-06	22	Subscriptions	Streaming	Expense	2025-06-09	Hobbiton Picture Stream	Bywater Checking	-12.95	
491	22	2025-06	23	Insurance	Car Insurance	Expense	2025-06-12	Brandybuck Mutual	Bywater Checking	-118.00	
492	22	2025-06	24	Food	Eating Out	Expense	2025-06-12	GREEN DRAGON INN 8812	Bywater Checking	-20.16	
493	22	2025-06	25	Household	Household Supplies	Expense	2025-06-13	Bywater Hardware	Bywater Checking	-107.45	
494	22	2025-06	26	Other	Venmo Pass-Through	Expense	2025-06-13	Venmo	Bywater Checking	-36.34	dinner split
495	22	2025-06	27	Food	Groceries	Expense	2025-06-14	Farmer Maggot's Farm Stand	Bywater Checking	-65.62	
496	22	2025-06	28	Food	Groceries	Expense	2025-06-15	Farmer Maggot's Farm Stand	Bywater Checking	-40.50	
497	22	2025-06	29	Debt	Student Loan	Expense	2025-06-15	Lembas Loan Servicing	Bywater Checking	-275.00	
498	22	2025-06	30	Food	Eating Out	Expense	2025-06-16	GREEN DRAGON INN 8812	Bywater Checking	-42.37	
499	22	2025-06	31	Food	Groceries	Expense	2025-06-16	Overhill Greengrocer	Bywater Checking	-39.69	
500	22	2025-06	32	Utilities	Electric	Expense	2025-06-18	SHIRE POWER & LIGHT	Bywater Checking	-88.25	
501	22	2025-06	33	Food	Groceries	Expense	2025-06-18	Farmer Maggot's Farm Stand	Bywater Checking	-43.75	
502	22	2025-06	34	Income	Rosie Paycheck	Income	2025-06-20	HOBBITON MILL PAYROLL	Bywater Checking	1880.00	
503	22	2025-06	35	Personal	Sam Fun Money	Expense	2025-06-20	Green Dragon Inn	Bywater Checking	-37.00	
504	22	2025-06	36	Food	Eating Out	Expense	2025-06-21	Michel Delving Kitchen	Bywater Checking	-43.36	
505	22	2025-06	37	Personal	Rosie Fun Money	Expense	2025-06-21	Bywater Books	Bywater Checking	-64.83	
506	22	2025-06	38	Utilities	Water	Expense	2025-06-21	Bywater Water Works	Bywater Checking	-52.00	
507	22	2025-06	39	Food	Groceries	Expense	2025-06-22	BYWATER MARKET #0412	Bywater Checking	-76.96	
508	22	2025-06	40	Fun	Date Night	Expense	2025-06-23	Green Dragon Inn	Bywater Checking	-28.20	
509	22	2025-06	41	Food	Groceries	Expense	2025-06-23	Farmer Maggot's Farm Stand	Bywater Checking	-76.15	
510	22	2025-06	42	Other	Venmo Pass-Through	Income	2025-06-24	Venmo	Bywater Checking	36.34	paid back
511	22	2025-06	43	Health	Medicine	Expense	2025-06-25	Michel Delving Chemist	Bywater Checking	-18.19	
512	22	2025-06	44	Personal	Rosie Fun Money	Expense	2025-06-25	Bywater Books	Bywater Checking	-70.58	
513	22	2025-06	45	Transportation	Fuel	Expense	2025-06-26	Shire Fuel Stop	Bywater Checking	-22.21	
514	22	2025-06	46	Transportation	Fuel	Expense	2025-06-27	Shire Fuel Stop	Bywater Checking	-35.54	
515	22	2025-06	47	Transportation	Fuel	Expense	2025-06-27	Frogmorton Fuel	Bywater Checking	-17.77	
516	22	2025-06	48	Transportation	Fuel	Expense	2025-06-28	Shire Fuel Stop	Bywater Checking	-17.03	
517	22	2025-06	49	Income	Sam Contract Income	Income	2025-06-28	Gaffer's Garden Works	Bywater Checking	666.14	
518	24	2026-06	2	Household	Household Supplies	Expense	2026-06-01	Bywater Hardware	Bywater Checking	-19.14	
519	24	2026-06	3	Household	Household Supplies	Expense	2026-06-01	Tuckborough Timber	Bywater Checking	-18.08	
520	24	2026-06	4	Housing	Rent	Expense	2026-06-01	Bywater Property Co	Bywater Checking	-1525.00	
521	24	2026-06	5	Food	Eating Out	Expense	2026-06-02	Michel Delving Kitchen	Bywater Checking	-59.30	
522	24	2026-06	6	Food	Groceries	Expense	2026-06-03	Overhill Greengrocer	Bywater Checking	-58.15	
523	24	2026-06	7	Savings	Emergency Fund	Expense	2026-06-04	Green Hills Credit Union	Bywater Checking	-300.00	
524	24	2026-06	8	Giving	Charity	Expense	2026-06-05	Bywater Parish Alms	Bywater Checking	-380.00	
525	24	2026-06	9	Income	Rosie Paycheck	Income	2026-06-05	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
526	24	2026-06	10	Personal	Sam Fun Money	Expense	2026-06-05	Green Dragon Inn	Bywater Checking	-20.85	
527	24	2026-06	11	Utilities	Internet	Expense	2026-06-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
528	24	2026-06	12	Health	Medicine	Expense	2026-06-08	Healing Hands Apothecary	Bywater Checking	-43.09	
529	24	2026-06	13	Personal	Sam Fun Money	Expense	2026-06-08	Westfarthing Mail Order	Bywater Checking	-34.28	
530	24	2026-06	14	Food	Eating Out	Expense	2026-06-09	Prancing Pony Takeaway	Bywater Checking	-78.73	
531	24	2026-06	15	Food	Groceries	Expense	2026-06-09	Farmer Maggot's Farm Stand	Bywater Checking	-93.69	
532	24	2026-06	16	Insurance	Renters Insurance	Expense	2026-06-09	Brandybuck Mutual	Bywater Checking	-22.00	
533	24	2026-06	17	Insurance	Car Insurance	Expense	2026-06-12	Brandybuck Mutual	Bywater Checking	-118.00	
534	24	2026-06	18	Food	Eating Out	Expense	2026-06-12	GREEN DRAGON INN 8812	Bywater Checking	-49.10	
535	24	2026-06	19	Transportation	Fuel	Expense	2026-06-12	Frogmorton Fuel	Bywater Checking	-47.86	
536	24	2026-06	20	Food	Groceries	Expense	2026-06-12	BYWATER MARKET #0412	Bywater Checking	-68.98	
537	24	2026-06	21	Transportation	Fuel	Expense	2026-06-13	Frogmorton Fuel	Bywater Checking	-61.00	
538	24	2026-06	22	Transportation	Fuel	Expense	2026-06-13	Frogmorton Fuel	Bywater Checking	-41.96	
539	24	2026-06	23	Fun	Date Night	Expense	2026-06-14	Green Dragon Inn	Bywater Checking	-52.60	
540	24	2026-06	24	Food	Groceries	Expense	2026-06-14	Farmer Maggot's Farm Stand	Bywater Checking	-82.92	
541	24	2026-06	25	Income	Sam Contract Income	Income	2026-06-14	Sackville Estates	Bywater Checking	2240.41	
542	24	2026-06	26	Debt	Student Loan	Expense	2026-06-15	Lembas Loan Servicing	Bywater Checking	-275.00	
543	24	2026-06	27	Personal	Rosie Fun Money	Expense	2026-06-16	Tea and Biscuits Cafe	Bywater Checking	-24.98	
544	24	2026-06	28	Fun	Date Night	Expense	2026-06-17	Hobbiton Picture House	Bywater Checking	-45.38	
545	24	2026-06	29	Food	Groceries	Expense	2026-06-17	Farmer Maggot's Farm Stand	Bywater Checking	-56.00	
546	24	2026-06	30	Utilities	Electric	Expense	2026-06-18	SHIRE POWER & LIGHT	Bywater Checking	-86.36	
547	24	2026-06	31	Household	Household Supplies	Expense	2026-06-18	Bywater Hardware	Bywater Checking	-22.70	
548	24	2026-06	32	Food	Groceries	Expense	2026-06-19	BYWATER MARKET #0412	Bywater Checking	-60.30	
549	24	2026-06	33	Income	Rosie Paycheck	Income	2026-06-19	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
550	24	2026-06	34	Food	Groceries	Expense	2026-06-20	Overhill Greengrocer	Bywater Checking	-74.30	
551	24	2026-06	35	Subscriptions	Streaming	Expense	2026-06-20	Hobbiton Picture Stream	Bywater Checking	-17.84	
552	24	2026-06	36	Personal	Rosie Fun Money	Expense	2026-06-21	Tea and Biscuits Cafe	Bywater Checking	-28.04	
553	24	2026-06	37	Personal	Rosie Fun Money	Expense	2026-06-21	Bywater Books	Bywater Checking	-25.00	
554	24	2026-06	38	Utilities	Water	Expense	2026-06-21	Bywater Water Works	Bywater Checking	-51.06	
555	24	2026-06	39	Food	Groceries	Expense	2026-06-23	BYWATER MARKET #0412	Bywater Checking	-50.61	
556	24	2026-06	40	Personal	Rosie Fun Money	Expense	2026-06-25	Westfarthing Mail Order	Bywater Checking	-40.27	
557	24	2026-06	41	Food	Groceries	Expense	2026-06-27	Overhill Greengrocer	Bywater Checking	-93.69	
558	24	2026-06	42	Food	Groceries	Expense	2026-06-27	BYWATER MARKET #0412	Bywater Checking	-88.30	
559	24	2026-06	43	Subscriptions	Streaming	Expense	2026-06-27	Bywater Songbook	Bywater Checking	-14.16	
560	24	2026-06	44	Personal	Sam Fun Money	Expense	2026-06-28	Bywater Seeds & Bulbs	Bywater Checking	-36.13	
561	26	2025-07	2	Housing	Rent	Expense	2025-07-01	Bywater Property Co	Bywater Checking	-1450.00	
562	26	2025-07	3	Food	Groceries	Expense	2025-07-02	Overhill Greengrocer	Bywater Checking	-87.38	
563	26	2025-07	4	Health	Medicine	Expense	2025-07-02	Healing Hands Apothecary	Bywater Checking	-34.33	
564	26	2025-07	5	Savings	Emergency Fund	Expense	2025-07-04	Green Hills Credit Union	Bywater Checking	-300.00	
565	26	2025-07	6	Income	Rosie Paycheck	Income	2025-07-04	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
566	26	2025-07	7	Subscriptions	Streaming	Expense	2025-07-04	Bywater Songbook	Bywater Checking	-18.67	
567	26	2025-07	8	Personal	Rosie Fun Money	Expense	2025-07-05	Bywater Books	Bywater Checking	-34.33	
568	26	2025-07	9	Utilities	Internet	Expense	2025-07-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
569	26	2025-07	10	Transportation	Fuel	Expense	2025-07-07	Frogmorton Fuel	Bywater Checking	-34.85	
570	26	2025-07	11	Food	Groceries	Expense	2025-07-07	BYWATER MARKET #0412	Bywater Checking	-84.56	
571	26	2025-07	12	Fun	Date Night	Expense	2025-07-09	Hobbiton Picture House	Bywater Checking	-40.05	
572	26	2025-07	13	Insurance	Renters Insurance	Expense	2025-07-09	Brandybuck Mutual	Bywater Checking	-22.00	
573	26	2025-07	14	Food	Eating Out	Expense	2025-07-10	GREEN DRAGON INN 8812	Bywater Checking	-23.73	
574	26	2025-07	15	Food	Eating Out	Expense	2025-07-11	GREEN DRAGON INN 8812	Bywater Checking	-36.99	
575	26	2025-07	16	Food	Groceries	Expense	2025-07-11	Farmer Maggot's Farm Stand	Bywater Checking	-92.08	
576	26	2025-07	17	Insurance	Car Insurance	Expense	2025-07-12	Brandybuck Mutual	Bywater Checking	-118.00	
577	26	2025-07	18	Personal	Sam Fun Money	Expense	2025-07-12	Bywater Seeds & Bulbs	Bywater Checking	-25.97	
578	26	2025-07	19	Food	Groceries	Expense	2025-07-13	Farmer Maggot's Farm Stand	Bywater Checking	-87.42	
579	26	2025-07	20	Food	Groceries	Expense	2025-07-13	Overhill Greengrocer	Bywater Checking	-72.34	
580	26	2025-07	21	Personal	Sam Fun Money	Expense	2025-07-13	Westfarthing Mail Order	Bywater Checking	-15.64	
581	26	2025-07	22	Fun	Date Night	Expense	2025-07-14	Green Dragon Inn	Bywater Checking	-52.33	
582	26	2025-07	23	Food	Eating Out	Expense	2025-07-14	Prancing Pony Takeaway	Bywater Checking	-35.41	
583	26	2025-07	24	Income	Sam Contract Income	Income	2025-07-15	Sackville Estates	Bywater Checking	921.02	
584	26	2025-07	25	Personal	Sam Fun Money	Expense	2025-07-15	Green Dragon Inn	Bywater Checking	-15.26	
585	26	2025-07	26	Debt	Student Loan	Expense	2025-07-15	Lembas Loan Servicing	Bywater Checking	-275.00	
586	26	2025-07	27	Giving	Charity	Expense	2025-07-18	Bywater Parish Alms	Bywater Checking	-255.18	
587	26	2025-07	28	Food	Eating Out	Expense	2025-07-18	Prancing Pony Takeaway	Bywater Checking	-28.01	
588	26	2025-07	29	Utilities	Electric	Expense	2025-07-18	SHIRE POWER & LIGHT	Bywater Checking	-130.80	
589	26	2025-07	30	Food	Groceries	Expense	2025-07-18	Farmer Maggot's Farm Stand	Bywater Checking	-62.95	
590	26	2025-07	31	Food	Groceries	Expense	2025-07-18	BYWATER MARKET #0412	Bywater Checking	-43.22	
591	26	2025-07	32	Income	Rosie Paycheck	Income	2025-07-18	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
592	26	2025-07	33	Giving	Charity	Expense	2025-07-19	Bywater Parish Alms	Bywater Checking	-124.82	
593	26	2025-07	34	Personal	Rosie Fun Money	Expense	2025-07-19	Westfarthing Mail Order	Bywater Checking	-32.12	
594	26	2025-07	35	Food	Groceries	Expense	2025-07-20	Overhill Greengrocer	Bywater Checking	-66.71	
595	26	2025-07	36	Income	Sam Contract Income	Income	2025-07-20	Gaffer's Garden Works	Bywater Checking	1208.85	
596	26	2025-07	37	Household	Household Supplies	Expense	2025-07-21	Michel Delving Emporium	Bywater Checking	-22.62	
597	26	2025-07	38	Personal	Rosie Fun Money	Expense	2025-07-21	Bywater Books	Bywater Checking	-34.35	
598	26	2025-07	39	Utilities	Water	Expense	2025-07-21	Bywater Water Works	Bywater Checking	-49.16	
599	26	2025-07	40	Transportation	Fuel	Expense	2025-07-22	Shire Fuel Stop	Bywater Checking	-28.12	
600	26	2025-07	41	Household	Household Supplies	Expense	2025-07-22	Michel Delving Emporium	Bywater Checking	-37.72	
601	26	2025-07	42	Personal	Sam Fun Money	Expense	2025-07-22	Westfarthing Mail Order	Bywater Checking	-36.64	
602	26	2025-07	43	Household	Household Supplies	Expense	2025-07-24	Bywater Hardware	Bywater Checking	-35.33	
603	26	2025-07	44	Personal	Rosie Fun Money	Expense	2025-07-24	Tea and Biscuits Cafe	Bywater Checking	-26.02	
604	26	2025-07	45	Transportation	Fuel	Expense	2025-07-25	Frogmorton Fuel	Bywater Checking	-28.67	
605	26	2025-07	46	Food	Groceries	Expense	2025-07-27	Farmer Maggot's Farm Stand	Bywater Checking	-89.26	
606	26	2025-07	47	Food	Groceries	Expense	2025-07-27	Overhill Greengrocer	Bywater Checking	-81.74	
607	26	2025-07	48	Food	Eating Out	Expense	2025-07-28	Prancing Pony Takeaway	Bywater Checking	-15.56	
608	26	2025-07	49	Transportation	Fuel	Expense	2025-07-28	Frogmorton Fuel	Bywater Checking	-55.09	
609	26	2025-07	50	Subscriptions	Streaming	Expense	2025-07-28	Hobbiton Picture Stream	Bywater Checking	-13.33	
610	28	2025-08	2	Food	Eating Out	Expense	2025-08-01	Michel Delving Kitchen	Bywater Checking	-71.02	
611	28	2025-08	3	Housing	Rent	Expense	2025-08-01	Bywater Property Co	Bywater Checking	-1450.00	
612	28	2025-08	4	Personal	Rosie Fun Money	Expense	2025-08-01	Bywater Books	Bywater Checking	-51.53	
613	28	2025-08	5	Income	Rosie Paycheck	Income	2025-08-01	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
614	28	2025-08	6	Transportation	Fuel	Expense	2025-08-02	Frogmorton Fuel	Bywater Checking	-45.16	
615	28	2025-08	7	Income	Sam Contract Income	Income	2025-08-02	Gaffer's Garden Works	Bywater Checking	599.26	
616	28	2025-08	8	Savings	Emergency Fund	Expense	2025-08-04	Green Hills Credit Union	Bywater Checking	-300.00	
617	28	2025-08	9	Personal	Sam Fun Money	Expense	2025-08-04	Westfarthing Mail Order	Bywater Checking	-64.51	
618	28	2025-08	10	Giving	Charity	Expense	2025-08-05	Bywater Parish Alms	Bywater Checking	-380.00	
619	28	2025-08	11	Food	Groceries	Expense	2025-08-05	Overhill Greengrocer	Bywater Checking	-81.03	
620	28	2025-08	12	Utilities	Internet	Expense	2025-08-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
621	28	2025-08	13	Health	Medicine	Expense	2025-08-07	Healing Hands Apothecary	Bywater Checking	-56.57	
622	28	2025-08	14	Other	Venmo Pass-Through	Expense	2025-08-07	Venmo	Bywater Checking	-17.38	dinner split
623	28	2025-08	15	Personal	Rosie Fun Money	Expense	2025-08-08	Bywater Books	Bywater Checking	-50.33	
624	28	2025-08	16	Insurance	Renters Insurance	Expense	2025-08-09	Brandybuck Mutual	Bywater Checking	-22.00	
625	28	2025-08	17	Income	Sam Contract Income	Income	2025-08-09	Sackville Estates	Bywater Checking	631.93	
626	28	2025-08	18	Personal	Sam Fun Money	Expense	2025-08-09	Green Dragon Inn	Bywater Checking	-53.66	
627	28	2025-08	19	Food	Eating Out	Expense	2025-08-10	Prancing Pony Takeaway	Bywater Checking	-68.86	
628	28	2025-08	20	Household	Household Supplies	Expense	2025-08-10	Michel Delving Emporium	Bywater Checking	-32.34	
629	28	2025-08	21	Income	Sam Contract Income	Income	2025-08-10	Sackville Estates	Bywater Checking	740.88	
630	28	2025-08	22	Subscriptions	Streaming	Expense	2025-08-10	Bywater Songbook	Bywater Checking	-17.89	
631	28	2025-08	23	Subscriptions	Streaming	Expense	2025-08-11	Hobbiton Picture Stream	Bywater Checking	-14.11	
632	28	2025-08	24	Insurance	Car Insurance	Expense	2025-08-12	Brandybuck Mutual	Bywater Checking	-118.00	
633	28	2025-08	25	Food	Groceries	Expense	2025-08-13	Farmer Maggot's Farm Stand	Bywater Checking	-72.59	
634	28	2025-08	26	Personal	Rosie Fun Money	Expense	2025-08-14	Bywater Books	Bywater Checking	-28.17	
635	28	2025-08	27	Income	Rosie Paycheck	Income	2025-08-15	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
636	28	2025-08	28	Debt	Student Loan	Expense	2025-08-15	Lembas Loan Servicing	Bywater Checking	-275.00	
637	28	2025-08	29	Food	Eating Out	Expense	2025-08-16	Prancing Pony Takeaway	Bywater Checking	-64.55	
638	28	2025-08	30	Utilities	Electric	Expense	2025-08-18	SHIRE POWER & LIGHT	Bywater Checking	-129.63	
639	28	2025-08	31	Fun	Date Night	Expense	2025-08-19	Green Dragon Inn	Bywater Checking	-121.22	
640	28	2025-08	32	Transportation	Fuel	Expense	2025-08-19	Frogmorton Fuel	Bywater Checking	-36.85	
641	28	2025-08	33	Other	Venmo Pass-Through	Income	2025-08-21	Venmo	Bywater Checking	17.38	paid back
642	28	2025-08	34	Utilities	Water	Expense	2025-08-21	Bywater Water Works	Bywater Checking	-48.36	
643	28	2025-08	35	Food	Groceries	Expense	2025-08-22	Farmer Maggot's Farm Stand	Bywater Checking	-83.61	
644	28	2025-08	36	Food	Groceries	Expense	2025-08-22	BYWATER MARKET #0412	Bywater Checking	-56.55	
645	28	2025-08	37	Food	Groceries	Expense	2025-08-22	Overhill Greengrocer	Bywater Checking	-47.27	
646	28	2025-08	38	Food	Groceries	Expense	2025-08-25	Farmer Maggot's Farm Stand	Bywater Checking	-63.31	
647	28	2025-08	39	Transportation	Fuel	Expense	2025-08-26	Frogmorton Fuel	Bywater Checking	-34.08	
648	28	2025-08	40	Food	Groceries	Expense	2025-08-26	Farmer Maggot's Farm Stand	Bywater Checking	-55.71	
649	28	2025-08	41	Household	Household Supplies	Expense	2025-08-27	Tuckborough Timber	Bywater Checking	-35.45	
650	28	2025-08	42	Food	Groceries	Expense	2025-08-28	Farmer Maggot's Farm Stand	Bywater Checking	-81.88	
651	28	2025-08	43	Food	Groceries	Expense	2025-08-28	Farmer Maggot's Farm Stand	Bywater Checking	-80.19	
652	28	2025-08	44	Income	Rosie Paycheck	Income	2025-08-29	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	three-paycheck month
653	30	2025-09	2	Housing	Rent	Expense	2025-09-01	Bywater Property Co	Bywater Checking	-1450.00	
654	30	2025-09	3	Food	Groceries	Expense	2025-09-02	Overhill Greengrocer	Bywater Checking	-116.87	
655	30	2025-09	4	Food	Eating Out	Expense	2025-09-03	Michel Delving Kitchen	Bywater Checking	-52.13	
656	30	2025-09	5	Health	Medicine	Expense	2025-09-03	Michel Delving Chemist	Bywater Checking	-10.94	
657	30	2025-09	6	Giving	Charity	Expense	2025-09-04	Bywater Parish Alms	Bywater Checking	-213.29	
658	30	2025-09	7	Savings	Emergency Fund	Expense	2025-09-04	Green Hills Credit Union	Bywater Checking	-300.00	
659	30	2025-09	8	Food	Groceries	Expense	2025-09-05	Overhill Greengrocer	Bywater Checking	-103.55	
660	30	2025-09	9	Household	Household Supplies	Expense	2025-09-05	Michel Delving Emporium	Bywater Checking	-17.49	
661	30	2025-09	10	Personal	Sam Fun Money	Expense	2025-09-05	Bywater Seeds & Bulbs	Bywater Checking	-16.79	
662	30	2025-09	11	Utilities	Internet	Expense	2025-09-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
663	30	2025-09	12	Personal	Sam Fun Money	Expense	2025-09-06	Bywater Seeds & Bulbs	Bywater Checking	-17.48	
664	30	2025-09	13	Food	Eating Out	Expense	2025-09-07	GREEN DRAGON INN 8812	Bywater Checking	-37.93	
665	30	2025-09	14	Transportation	Fuel	Expense	2025-09-07	Frogmorton Fuel	Bywater Checking	-35.93	
666	30	2025-09	15	Food	Groceries	Expense	2025-09-07	Overhill Greengrocer	Bywater Checking	-82.84	
667	30	2025-09	16	Giving	Charity	Expense	2025-09-09	Bywater Parish Alms	Bywater Checking	-166.71	
668	30	2025-09	17	Food	Groceries	Expense	2025-09-09	Overhill Greengrocer	Bywater Checking	-116.90	
669	30	2025-09	18	Insurance	Renters Insurance	Expense	2025-09-09	Brandybuck Mutual	Bywater Checking	-22.00	
670	30	2025-09	19	Food	Groceries	Expense	2025-09-11	Farmer Maggot's Farm Stand	Bywater Checking	-71.01	
671	30	2025-09	20	Insurance	Car Insurance	Expense	2025-09-12	Brandybuck Mutual	Bywater Checking	-118.00	
672	30	2025-09	21	Household	Household Supplies	Expense	2025-09-12	Tuckborough Timber	Bywater Checking	-26.67	
673	30	2025-09	22	Income	Rosie Paycheck	Income	2025-09-12	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
674	30	2025-09	23	Personal	Sam Fun Money	Expense	2025-09-13	Bywater Seeds & Bulbs	Bywater Checking	-24.34	
675	30	2025-09	24	Transportation	Car Maintenance	Expense	2025-09-14	Gamgee & Sons Garage	Bywater Checking	-108.03	
676	30	2025-09	25	Transportation	Fuel	Expense	2025-09-14	Frogmorton Fuel	Bywater Checking	-39.28	
677	30	2025-09	26	Food	Groceries	Expense	2025-09-15	Farmer Maggot's Farm Stand	Bywater Checking	-73.97	
678	30	2025-09	27	Health	Medicine	Expense	2025-09-15	Michel Delving Chemist	Bywater Checking	-17.35	
679	30	2025-09	28	Personal	Rosie Fun Money	Expense	2025-09-15	Westfarthing Mail Order	Bywater Checking	-35.46	
680	30	2025-09	29	Subscriptions	Streaming	Expense	2025-09-15	Hobbiton Picture Stream	Bywater Checking	-11.10	
681	30	2025-09	30	Debt	Student Loan	Expense	2025-09-15	Lembas Loan Servicing	Bywater Checking	-275.00	
682	30	2025-09	31	Transportation	Fuel	Expense	2025-09-16	Shire Fuel Stop	Bywater Checking	-43.13	
683	30	2025-09	32	Personal	Rosie Fun Money	Expense	2025-09-17	Bywater Books	Bywater Checking	-53.20	
684	30	2025-09	33	Utilities	Electric	Expense	2025-09-18	SHIRE POWER & LIGHT	Bywater Checking	-97.73	
685	30	2025-09	34	Personal	Sam Fun Money	Expense	2025-09-18	Green Dragon Inn	Bywater Checking	-27.44	
686	30	2025-09	35	Utilities	Water	Expense	2025-09-21	Bywater Water Works	Bywater Checking	-44.60	
687	30	2025-09	36	Household	Household Supplies	Expense	2025-09-23	Bywater Hardware	Bywater Checking	-24.11	
688	30	2025-09	37	Food	Eating Out	Expense	2025-09-25	GREEN DRAGON INN 8812	Bywater Checking	-51.07	
689	30	2025-09	38	Subscriptions	Streaming	Expense	2025-09-25	Bywater Songbook	Bywater Checking	-20.90	
690	30	2025-09	39	Food	Eating Out	Expense	2025-09-26	Prancing Pony Takeaway	Bywater Checking	-34.75	
691	30	2025-09	40	Income	Rosie Paycheck	Income	2025-09-26	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
692	30	2025-09	41	Income	Sam Contract Income	Income	2025-09-27	Gaffer's Garden Works	Bywater Checking	2187.58	
693	30	2025-09	42	Food	Groceries	Expense	2025-09-28	Farmer Maggot's Farm Stand	Bywater Checking	-113.91	
694	32	2025-10	2	Housing	Rent	Expense	2025-10-01	Bywater Property Co	Bywater Checking	-1525.00	
695	32	2025-10	3	Food	Eating Out	Expense	2025-10-03	Michel Delving Kitchen	Bywater Checking	-55.05	
696	32	2025-10	4	Food	Groceries	Expense	2025-10-03	Overhill Greengrocer	Bywater Checking	-72.69	
697	32	2025-10	5	Food	Groceries	Expense	2025-10-03	Farmer Maggot's Farm Stand	Bywater Checking	-60.05	
698	32	2025-10	6	Savings	Emergency Fund	Expense	2025-10-04	Green Hills Credit Union	Bywater Checking	-300.00	
699	32	2025-10	7	Personal	Sam Fun Money	Expense	2025-10-04	Bywater Seeds & Bulbs	Bywater Checking	-46.23	
700	32	2025-10	8	Giving	Charity	Expense	2025-10-05	Bywater Parish Alms	Bywater Checking	-380.00	
701	32	2025-10	9	Food	Groceries	Expense	2025-10-05	BYWATER MARKET #0412	Bywater Checking	-62.16	
702	32	2025-10	10	Utilities	Internet	Expense	2025-10-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
703	32	2025-10	11	Subscriptions	Streaming	Expense	2025-10-06	Bywater Songbook	Bywater Checking	-15.05	
704	32	2025-10	12	Transportation	Fuel	Expense	2025-10-08	Frogmorton Fuel	Bywater Checking	-15.67	
705	32	2025-10	13	Food	Groceries	Expense	2025-10-08	Farmer Maggot's Farm Stand	Bywater Checking	-85.33	
706	32	2025-10	14	Health	Medicine	Expense	2025-10-08	Michel Delving Chemist	Bywater Checking	-23.86	
707	32	2025-10	15	Personal	Rosie Fun Money	Expense	2025-10-08	Westfarthing Mail Order	Bywater Checking	-38.27	
708	32	2025-10	16	Insurance	Renters Insurance	Expense	2025-10-09	Brandybuck Mutual	Bywater Checking	-22.00	
709	32	2025-10	17	Food	Eating Out	Expense	2025-10-10	GREEN DRAGON INN 8812	Bywater Checking	-36.45	
710	32	2025-10	18	Income	Rosie Paycheck	Income	2025-10-10	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
711	32	2025-10	19	Food	Groceries	Expense	2025-10-11	Farmer Maggot's Farm Stand	Bywater Checking	-49.51	
712	32	2025-10	20	Insurance	Car Insurance	Expense	2025-10-12	Brandybuck Mutual	Bywater Checking	-118.00	
713	32	2025-10	21	Transportation	Car Maintenance	Expense	2025-10-12	Gamgee & Sons Garage	Bywater Checking	-67.22	
714	32	2025-10	22	Transportation	Fuel	Expense	2025-10-12	Frogmorton Fuel	Bywater Checking	-32.45	
715	32	2025-10	23	Food	Groceries	Expense	2025-10-12	Farmer Maggot's Farm Stand	Bywater Checking	-53.73	
716	32	2025-10	24	Food	Groceries	Expense	2025-10-13	Overhill Greengrocer	Bywater Checking	-73.74	
717	32	2025-10	25	Food	Groceries	Expense	2025-10-14	Overhill Greengrocer	Bywater Checking	-69.53	
718	32	2025-10	26	Debt	Student Loan	Expense	2025-10-15	Lembas Loan Servicing	Bywater Checking	-275.00	
719	32	2025-10	27	Food	Groceries	Expense	2025-10-16	BYWATER MARKET #0412	Bywater Checking	-82.17	
720	32	2025-10	28	Personal	Sam Fun Money	Expense	2025-10-16	Green Dragon Inn	Bywater Checking	-19.73	
721	32	2025-10	29	Fun	Date Night	Expense	2025-10-17	Green Dragon Inn	Bywater Checking	-51.35	
722	32	2025-10	30	Food	Groceries	Expense	2025-10-17	Farmer Maggot's Farm Stand	Bywater Checking	-69.59	
723	32	2025-10	31	Income	Sam Contract Income	Income	2025-10-17	Gaffer's Garden Works	Bywater Checking	2021.62	
724	32	2025-10	32	Utilities	Electric	Expense	2025-10-18	SHIRE POWER & LIGHT	Bywater Checking	-102.71	
725	32	2025-10	33	Household	Household Supplies	Expense	2025-10-18	Bywater Hardware	Bywater Checking	-44.67	
726	32	2025-10	34	Personal	Rosie Fun Money	Expense	2025-10-18	Bywater Books	Bywater Checking	-38.28	
727	32	2025-10	35	Fun	Date Night	Expense	2025-10-19	Hobbiton Picture House	Bywater Checking	-26.21	
728	32	2025-10	36	Personal	Sam Fun Money	Expense	2025-10-19	Green Dragon Inn	Bywater Checking	-27.43	
729	32	2025-10	37	Food	Eating Out	Expense	2025-10-20	Prancing Pony Takeaway	Bywater Checking	-68.44	
730	32	2025-10	38	Transportation	Fuel	Expense	2025-10-20	Shire Fuel Stop	Bywater Checking	-26.98	
731	32	2025-10	39	Utilities	Water	Expense	2025-10-21	Bywater Water Works	Bywater Checking	-45.87	
732	32	2025-10	40	Household	Household Supplies	Expense	2025-10-22	Tuckborough Timber	Bywater Checking	-36.46	
733	32	2025-10	41	Transportation	Fuel	Expense	2025-10-23	Frogmorton Fuel	Bywater Checking	-33.20	
734	32	2025-10	42	Income	Rosie Paycheck	Income	2025-10-24	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
735	32	2025-10	43	Subscriptions	Streaming	Expense	2025-10-25	Hobbiton Picture Stream	Bywater Checking	-16.95	
736	32	2025-10	44	Health	Medicine	Expense	2025-10-26	Healing Hands Apothecary	Bywater Checking	-15.91	
737	32	2025-10	45	Personal	Rosie Fun Money	Expense	2025-10-26	Bywater Books	Bywater Checking	-37.36	
738	32	2025-10	46	Food	Eating Out	Expense	2025-10-27	GREEN DRAGON INN 8812	Bywater Checking	-34.23	
739	32	2025-10	47	Food	Groceries	Expense	2025-10-27	Overhill Greengrocer	Bywater Checking	-105.35	
740	32	2025-10	48	Transportation	Fuel	Expense	2025-10-28	Frogmorton Fuel	Bywater Checking	-29.16	
741	34	2025-11	2	Housing	Rent	Expense	2025-11-01	Bywater Property Co	Bywater Checking	-1525.00	
742	34	2025-11	3	Income	Sam Contract Income	Income	2025-11-01	Sackville Estates	Bywater Checking	373.56	
743	34	2025-11	4	Savings	Emergency Fund	Expense	2025-11-04	Green Hills Credit Union	Bywater Checking	-300.00	
744	34	2025-11	5	Giving	Charity	Expense	2025-11-05	Bywater Parish Alms	Bywater Checking	-380.00	
745	34	2025-11	6	Food	Groceries	Expense	2025-11-05	Farmer Maggot's Farm Stand	Bywater Checking	-61.63	
746	34	2025-11	7	Transportation	Fuel	Expense	2025-11-06	Frogmorton Fuel	Bywater Checking	-34.16	
747	34	2025-11	8	Food	Groceries	Expense	2025-11-06	BYWATER MARKET #0412	Bywater Checking	-69.29	
748	34	2025-11	9	Utilities	Internet	Expense	2025-11-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
749	34	2025-11	10	Income	Rosie Paycheck	Income	2025-11-07	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
750	34	2025-11	11	Personal	Rosie Fun Money	Expense	2025-11-08	Bywater Books	Bywater Checking	-50.75	
751	34	2025-11	12	Food	Groceries	Expense	2025-11-09	Farmer Maggot's Farm Stand	Bywater Checking	-52.15	
752	34	2025-11	13	Food	Groceries	Expense	2025-11-09	BYWATER MARKET #0412	Bywater Checking	-43.62	
753	34	2025-11	14	Insurance	Renters Insurance	Expense	2025-11-09	Brandybuck Mutual	Bywater Checking	-22.00	
754	34	2025-11	15	Personal	Rosie Fun Money	Expense	2025-11-09	Bywater Books	Bywater Checking	-36.11	
755	34	2025-11	16	Income	Sam Contract Income	Income	2025-11-10	Sackville Estates	Bywater Checking	636.76	
756	34	2025-11	17	Subscriptions	Streaming	Expense	2025-11-10	Hobbiton Picture Stream	Bywater Checking	-22.04	
757	34	2025-11	18	Food	Groceries	Expense	2025-11-11	Overhill Greengrocer	Bywater Checking	-91.98	
758	34	2025-11	19	Food	Groceries	Expense	2025-11-11	Farmer Maggot's Farm Stand	Bywater Checking	-73.01	
759	34	2025-11	20	Insurance	Car Insurance	Expense	2025-11-12	Brandybuck Mutual	Bywater Checking	-118.00	
760	34	2025-11	21	Food	Groceries	Expense	2025-11-14	BYWATER MARKET #0412	Bywater Checking	-48.36	
761	34	2025-11	22	Health	Medicine	Expense	2025-11-15	Healing Hands Apothecary	Bywater Checking	-25.38	
762	34	2025-11	23	Debt	Student Loan	Expense	2025-11-15	Lembas Loan Servicing	Bywater Checking	-275.00	
763	34	2025-11	24	Food	Groceries	Expense	2025-11-16	Farmer Maggot's Farm Stand	Bywater Checking	-52.15	
764	34	2025-11	25	Transportation	Fuel	Expense	2025-11-17	Frogmorton Fuel	Bywater Checking	-31.19	
765	34	2025-11	26	Income	Sam Contract Income	Income	2025-11-17	Sackville Estates	Bywater Checking	772.62	
766	34	2025-11	27	Utilities	Electric	Expense	2025-11-18	SHIRE POWER & LIGHT	Bywater Checking	-89.96	
767	34	2025-11	28	Food	Groceries	Expense	2025-11-18	Overhill Greengrocer	Bywater Checking	-41.72	
768	34	2025-11	29	Personal	Rosie Fun Money	Expense	2025-11-18	Bywater Books	Bywater Checking	-30.87	
769	34	2025-11	30	Personal	Sam Fun Money	Expense	2025-11-19	Westfarthing Mail Order	Bywater Checking	-43.34	
770	34	2025-11	31	Fun	Date Night	Expense	2025-11-20	Transfer to Holiday	Bywater Checking	-60.00	covered the toy fund
771	34	2025-11	32	Savings	Holiday	Expense	2025-11-20	Transfer from Date Night	Bywater Checking	60.00	covered the toy fund
772	34	2025-11	33	Household	Household Supplies	Expense	2025-11-20	Bywater Hardware	Bywater Checking	-103.03	
773	34	2025-11	34	Income	Rosie Paycheck	Income	2025-11-21	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
774	34	2025-11	35	Utilities	Water	Expense	2025-11-21	Bywater Water Works	Bywater Checking	-49.87	
775	34	2025-11	36	Transportation	Fuel	Expense	2025-11-22	Frogmorton Fuel	Bywater Checking	-32.67	
776	34	2025-11	37	Food	Eating Out	Expense	2025-11-23	GREEN DRAGON INN 8812	Bywater Checking	-51.29	
777	34	2025-11	38	Food	Eating Out	Expense	2025-11-23	GREEN DRAGON INN 8812	Bywater Checking	-47.78	
778	34	2025-11	39	Transportation	Fuel	Expense	2025-11-23	Frogmorton Fuel	Bywater Checking	-34.18	
779	34	2025-11	40	Transportation	Fuel	Expense	2025-11-23	Shire Fuel Stop	Bywater Checking	-18.19	
780	34	2025-11	41	Subscriptions	Streaming	Expense	2025-11-23	Bywater Songbook	Bywater Checking	-9.96	
781	34	2025-11	42	Health	Medicine	Expense	2025-11-24	Healing Hands Apothecary	Bywater Checking	-49.05	
782	34	2025-11	43	Fun	Date Night	Expense	2025-11-25	Hobbiton Picture House	Bywater Checking	-73.64	
783	34	2025-11	44	Food	Groceries	Expense	2025-11-25	BYWATER MARKET #0412	Bywater Checking	-90.08	
784	34	2025-11	45	Personal	Sam Fun Money	Expense	2025-11-25	Westfarthing Mail Order	Bywater Checking	-47.37	
785	34	2025-11	46	Food	Groceries	Expense	2025-11-26	BYWATER MARKET #0412	Bywater Checking	-90.08	
786	34	2025-11	47	Food	Eating Out	Expense	2025-11-28	Prancing Pony Takeaway	Bywater Checking	-75.17	
787	36	2025-12	2	Food	Eating Out	Expense	2025-12-01	Prancing Pony Takeaway	Bywater Checking	-21.54	
788	36	2025-12	3	Housing	Rent	Expense	2025-12-01	Bywater Property Co	Bywater Checking	-1525.00	
789	36	2025-12	4	Transportation	Fuel	Expense	2025-12-02	Frogmorton Fuel	Bywater Checking	-38.11	
790	36	2025-12	5	Fun	Date Night	Expense	2025-12-03	Hobbiton Picture House	Bywater Checking	-53.63	
791	36	2025-12	6	Transportation	Fuel	Expense	2025-12-03	Shire Fuel Stop	Bywater Checking	-30.11	
792	36	2025-12	7	Other	Venmo Pass-Through	Income	2025-12-03	Venmo	Bywater Checking	15.12	paid back
793	36	2025-12	8	Savings	Emergency Fund	Expense	2025-12-04	Green Hills Credit Union	Bywater Checking	-300.00	
794	36	2025-12	9	Other	Venmo Pass-Through	Expense	2025-12-04	Venmo	Bywater Checking	-15.12	dinner split
795	36	2025-12	10	Giving	Charity	Expense	2025-12-05	Bywater Parish Alms	Bywater Checking	-380.00	
796	36	2025-12	11	Food	Groceries	Expense	2025-12-05	Overhill Greengrocer	Bywater Checking	-127.84	
797	36	2025-12	12	Income	Rosie Paycheck	Income	2025-12-05	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
798	36	2025-12	13	Subscriptions	Streaming	Expense	2025-12-05	Bywater Songbook	Bywater Checking	-14.38	
799	36	2025-12	14	Utilities	Internet	Expense	2025-12-06	Hobbit Hole Fibre	Bywater Checking	-65.00	
800	36	2025-12	15	Health	Medicine	Expense	2025-12-06	Michel Delving Chemist	Bywater Checking	-47.33	
801	36	2025-12	16	Personal	Rosie Fun Money	Expense	2025-12-06	Bywater Books	Bywater Checking	-72.32	
802	36	2025-12	17	Subscriptions	Streaming	Expense	2025-12-06	Hobbiton Picture Stream	Bywater Checking	-17.62	
803	36	2025-12	18	Fun	Date Night	Expense	2025-12-07	Green Dragon Inn	Bywater Checking	-42.35	
804	36	2025-12	19	Transportation	Car Maintenance	Expense	2025-12-09	Gamgee & Sons Garage	Bywater Checking	-157.18	
805	36	2025-12	20	Insurance	Renters Insurance	Expense	2025-12-09	Brandybuck Mutual	Bywater Checking	-22.00	
806	36	2025-12	21	Personal	Rosie Fun Money	Expense	2025-12-09	Bywater Books	Bywater Checking	-37.80	
807	36	2025-12	22	Food	Groceries	Expense	2025-12-10	Farmer Maggot's Farm Stand	Bywater Checking	-88.74	
808	36	2025-12	23	Personal	Sam Fun Money	Expense	2025-12-10	Green Dragon Inn	Bywater Checking	-42.51	
809	36	2025-12	24	Household	Household Supplies	Expense	2025-12-11	Michel Delving Emporium	Bywater Checking	-64.76	
810	36	2025-12	25	Insurance	Car Insurance	Expense	2025-12-12	Brandybuck Mutual	Bywater Checking	-118.00	
811	36	2025-12	26	Transportation	Fuel	Expense	2025-12-12	Frogmorton Fuel	Bywater Checking	-27.44	
812	36	2025-12	27	Food	Groceries	Expense	2025-12-12	Farmer Maggot's Farm Stand	Bywater Checking	-67.71	
813	36	2025-12	28	Food	Groceries	Expense	2025-12-14	BYWATER MARKET #0412	Bywater Checking	-150.40	
814	36	2025-12	29	Personal	Sam Fun Money	Expense	2025-12-14	Bywater Seeds & Bulbs	Bywater Checking	-41.82	
815	36	2025-12	30	Food	Eating Out	Expense	2025-12-15	GREEN DRAGON INN 8812	Bywater Checking	-12.96	
816	36	2025-12	31	Savings	Holiday	Expense	2025-12-15	Westfarthing Mail Order	Bywater Checking	-83.81	holiday
817	36	2025-12	32	Debt	Student Loan	Expense	2025-12-15	Lembas Loan Servicing	Bywater Checking	-275.00	
818	36	2025-12	33	Food	Eating Out	Expense	2025-12-16	GREEN DRAGON INN 8812	Bywater Checking	-24.99	
819	36	2025-12	34	Food	Eating Out	Expense	2025-12-16	GREEN DRAGON INN 8812	Bywater Checking	-15.80	
820	36	2025-12	35	Transportation	Fuel	Expense	2025-12-17	Frogmorton Fuel	Bywater Checking	-30.87	
821	36	2025-12	36	Income	Sam Contract Income	Income	2025-12-17	Gaffer's Garden Works	Bywater Checking	1644.92	
822	36	2025-12	37	Utilities	Electric	Expense	2025-12-18	SHIRE POWER & LIGHT	Bywater Checking	-124.34	
823	36	2025-12	38	Income	Rosie Paycheck	Income	2025-12-19	HOBBITON MILL PAYROLL	Bywater Checking	1960.00	
824	36	2025-12	39	Savings	Holiday	Expense	2025-12-20	Hobbiton Toys	Bywater Checking	-187.07	holiday
825	36	2025-12	40	Utilities	Water	Expense	2025-12-21	Bywater Water Works	Bywater Checking	-43.27	
826	36	2025-12	41	Savings	Holiday	Expense	2025-12-22	Bywater Market	Bywater Checking	-109.12	holiday
827	36	2025-12	42	Personal	Rosie Fun Money	Expense	2025-12-24	Tea and Biscuits Cafe	Bywater Checking	-33.69	
828	36	2025-12	43	Food	Eating Out	Expense	2025-12-25	GREEN DRAGON INN 8812	Bywater Checking	-24.70	
829	36	2025-12	44	Food	Groceries	Expense	2025-12-26	Farmer Maggot's Farm Stand	Bywater Checking	-112.80	
830	36	2025-12	45	Giving	Charity	Expense	2025-12-27	Bywater Parish Alms	Bywater Checking	-200.00	holiday
831	36	2025-12	46	Transportation	Fuel	Expense	2025-12-27	Frogmorton Fuel	Bywater Checking	-29.74	
832	36	2025-12	47	Food	Groceries	Expense	2025-12-27	Overhill Greengrocer	Bywater Checking	-111.30	
833	36	2025-12	48	Food	Groceries	Expense	2025-12-27	Overhill Greengrocer	Bywater Checking	-64.67	
834	36	2025-12	49	Food	Eating Out	Expense	2025-12-28	Michel Delving Kitchen	Bywater Checking	-18.38	
\.


--
-- Data for Name: upload_batches; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.upload_batches (id, created_at, uploaded_by, results) FROM stdin;
\.


--
-- Data for Name: upload_pending; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.upload_pending (id, batch, filename, data, created_by, created_at) FROM stdin;
\.


--
-- Data for Name: webhook_deliveries; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.webhook_deliveries (id, created_at, event, month, target, ok, http_status, error, duration_ms) FROM stdin;
\.


--
-- Data for Name: webhook_months_notified; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.webhook_months_notified (month, notified_at) FROM stdin;
\.


--
-- Name: api_tokens_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.api_tokens_id_seq', 1, false);


--
-- Name: budget_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.budget_items_id_seq', 414, true);


--
-- Name: build_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.build_log_id_seq', 1, true);


--
-- Name: review_jobs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.review_jobs_id_seq', 1, false);


--
-- Name: source_file_history_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.source_file_history_id_seq', 1, false);


--
-- Name: source_files_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.source_files_id_seq', 36, true);


--
-- Name: source_profiles_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.source_profiles_id_seq', 1, false);


--
-- Name: transactions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.transactions_id_seq', 834, true);


--
-- Name: upload_batches_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.upload_batches_id_seq', 1, false);


--
-- Name: upload_pending_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.upload_pending_id_seq', 1, false);


--
-- Name: webhook_deliveries_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.webhook_deliveries_id_seq', 1, false);


--
-- Name: api_tokens api_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.api_tokens
    ADD CONSTRAINT api_tokens_pkey PRIMARY KEY (id);


--
-- Name: api_tokens api_tokens_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.api_tokens
    ADD CONSTRAINT api_tokens_token_hash_key UNIQUE (token_hash);


--
-- Name: auth_sessions auth_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.auth_sessions
    ADD CONSTRAINT auth_sessions_pkey PRIMARY KEY (id_hash);


--
-- Name: budget_items budget_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_items
    ADD CONSTRAINT budget_items_pkey PRIMARY KEY (id);


--
-- Name: build_log build_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.build_log
    ADD CONSTRAINT build_log_pkey PRIMARY KEY (id);


--
-- Name: cpi cpi_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cpi
    ADD CONSTRAINT cpi_pkey PRIMARY KEY (month);


--
-- Name: datasets datasets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.datasets
    ADD CONSTRAINT datasets_pkey PRIMARY KEY (name);


--
-- Name: goals goals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.goals
    ADD CONSTRAINT goals_pkey PRIMARY KEY (key);


--
-- Name: item_mapping item_mapping_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.item_mapping
    ADD CONSTRAINT item_mapping_pkey PRIMARY KEY (item);


--
-- Name: life_events life_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.life_events
    ADD CONSTRAINT life_events_pkey PRIMARY KEY (month, label);


--
-- Name: review_jobs review_jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review_jobs
    ADD CONSTRAINT review_jobs_pkey PRIMARY KEY (id);


--
-- Name: reviews reviews_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews
    ADD CONSTRAINT reviews_pkey PRIMARY KEY (month);


--
-- Name: schema_migrations schema_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.schema_migrations
    ADD CONSTRAINT schema_migrations_pkey PRIMARY KEY (filename);


--
-- Name: settings settings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.settings
    ADD CONSTRAINT settings_pkey PRIMARY KEY (key);


--
-- Name: source_file_history source_file_history_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_file_history
    ADD CONSTRAINT source_file_history_pkey PRIMARY KEY (id);


--
-- Name: source_files source_files_kind_budget_month_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_files
    ADD CONSTRAINT source_files_kind_budget_month_key UNIQUE (kind, budget_month);


--
-- Name: source_files source_files_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_files
    ADD CONSTRAINT source_files_pkey PRIMARY KEY (id);


--
-- Name: source_profiles source_profiles_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_profiles
    ADD CONSTRAINT source_profiles_name_key UNIQUE (name);


--
-- Name: source_profiles source_profiles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_profiles
    ADD CONSTRAINT source_profiles_pkey PRIMARY KEY (id);


--
-- Name: transactions transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_pkey PRIMARY KEY (id);


--
-- Name: upload_batches upload_batches_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_batches
    ADD CONSTRAINT upload_batches_pkey PRIMARY KEY (id);


--
-- Name: upload_pending upload_pending_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_pending
    ADD CONSTRAINT upload_pending_pkey PRIMARY KEY (id);


--
-- Name: webhook_deliveries webhook_deliveries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.webhook_deliveries
    ADD CONSTRAINT webhook_deliveries_pkey PRIMARY KEY (id);


--
-- Name: webhook_months_notified webhook_months_notified_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.webhook_months_notified
    ADD CONSTRAINT webhook_months_notified_pkey PRIMARY KEY (month);


--
-- Name: api_tokens_owner_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX api_tokens_owner_idx ON public.api_tokens USING btree (owner_email, created_at DESC);


--
-- Name: auth_sessions_expires_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX auth_sessions_expires_at ON public.auth_sessions USING btree (expires_at);


--
-- Name: budget_items_bm; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX budget_items_bm ON public.budget_items USING btree (budget_month);


--
-- Name: ledger_bm; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ledger_bm ON public.ledger USING btree (budget_month);


--
-- Name: review_jobs_one_active; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX review_jobs_one_active ON public.review_jobs USING btree (month) WHERE (state = ANY (ARRAY['queued'::text, 'running'::text]));


--
-- Name: source_file_history_month_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX source_file_history_month_idx ON public.source_file_history USING btree (budget_month, kind, event_at DESC);


--
-- Name: transactions_bm; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX transactions_bm ON public.transactions USING btree (budget_month);


--
-- Name: upload_pending_batch_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX upload_pending_batch_idx ON public.upload_pending USING btree (batch);


--
-- Name: webhook_deliveries_created_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX webhook_deliveries_created_idx ON public.webhook_deliveries USING btree (created_at DESC, id DESC);


--
-- Name: budget_items budget_items_source_file_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.budget_items
    ADD CONSTRAINT budget_items_source_file_id_fkey FOREIGN KEY (source_file_id) REFERENCES public.source_files(id) ON DELETE CASCADE;


--
-- Name: source_files source_files_profile_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.source_files
    ADD CONSTRAINT source_files_profile_id_fkey FOREIGN KEY (profile_id) REFERENCES public.source_profiles(id) ON DELETE RESTRICT;


--
-- Name: transactions transactions_source_file_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_source_file_id_fkey FOREIGN KEY (source_file_id) REFERENCES public.source_files(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--


