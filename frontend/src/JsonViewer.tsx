type Props = {
  value?: unknown;
};

export default function JsonViewer({ value }: Props) {
  return <pre className="json-block">{JSON.stringify(value ?? {}, null, 2)}</pre>;
}
