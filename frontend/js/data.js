/* Synthetic sample data (demo mode). Field names match API_CONTRACT.md */
const CATEGORIES = ["Food and supplies","Office expenses","Equipment","Transportation","Other expenses","Income"];

const SEED = {
  invoices: [
    {id:"i1",invoice_number:"INV-1041",invoice_date:"2026-12-02",supplier_name:"Karachi Paper House",total_amount:18500,tax_amount:2822,payment_info:"Bank transfer"},
    {id:"i2",invoice_number:"INV-1042",invoice_date:"2026-12-05",supplier_name:"Indus Electronics",total_amount:96000,tax_amount:14644,payment_info:"Bank transfer"},
    {id:"i3",invoice_number:"INV-1043",invoice_date:"2026-12-09",supplier_name:"Fresh Mart Traders",total_amount:24750,tax_amount:3775,payment_info:"Cheque"},
    {id:"i4",invoice_number:"INV-1044",invoice_date:"2026-12-12",supplier_name:"Swift Cargo",total_amount:12800,tax_amount:1953,payment_info:"Bank transfer"},
    {id:"i5",invoice_number:"INV-1045",invoice_date:"2026-12-15",supplier_name:"City Stationers",total_amount:7300,tax_amount:1114,payment_info:"Cash"},
    {id:"i6",invoice_number:"INV-1046",invoice_date:"2026-12-18",supplier_name:"Office Furnish Co",total_amount:43000,tax_amount:6559,payment_info:"Bank transfer"},
    {id:"i7",invoice_number:"INV-1044",invoice_date:"2026-12-12",supplier_name:"Swift Cargo",total_amount:12800,tax_amount:1953,payment_info:"Bank transfer"}
  ],
  transactions: [
    {id:"t01",date:"2026-07-10",description:"Customer payments July",amount:310000,category:"Income"},
    {id:"t02",date:"2026-07-18",description:"Shop rent and utilities",amount:-182000,category:"Other expenses"},
    {id:"t03",date:"2026-08-11",description:"Customer payments August",amount:342000,category:"Income"},
    {id:"t04",date:"2026-08-19",description:"Wholesale stock purchase",amount:-205000,category:"Food and supplies"},
    {id:"t05",date:"2026-09-09",description:"Customer payments September",amount:298000,category:"Income"},
    {id:"t06",date:"2026-09-21",description:"Delivery van fuel",amount:-64000,category:"Transportation"},
    {id:"t07",date:"2026-10-12",description:"Customer payments October",amount:365000,category:"Income"},
    {id:"t08",date:"2026-10-20",description:"Billing computer",amount:-138000,category:"Equipment"},
    {id:"t09",date:"2026-11-10",description:"Customer payments November",amount:388000,category:"Income"},
    {id:"t10",date:"2026-11-22",description:"Wholesale stock purchase",amount:-231000,category:"Food and supplies"},
    {id:"t11",date:"2026-12-03",description:"Karachi Paper House",amount:-18500,category:"Office expenses"},
    {id:"t12",date:"2026-12-06",description:"Indus Electronics",amount:-96000,category:"Equipment"},
    {id:"t13",date:"2026-12-10",description:"Fresh Mart Traders",amount:-27450,category:"Food and supplies"},
    {id:"t14",date:"2026-12-13",description:"Swift Cargo",amount:-12800,category:"Transportation"},
    {id:"t15",date:"2026-12-16",description:"City Stationers",amount:-7300,category:"Office expenses"},
    {id:"t16",date:"2026-12-20",description:"Customer payments December",amount:402000,category:"Income"}
  ],
  reviewed: [],   // alert ids marked as reviewed
  decisions: {}   // invoice id -> "confirmed" | "rejected"
};
