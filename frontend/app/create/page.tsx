import Create from "@/components/Create";
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ sample?: string; document?: string }>;
}) {
  const q = await searchParams;
  return <Create sample={q.sample} documentId={q.document} />;
}
