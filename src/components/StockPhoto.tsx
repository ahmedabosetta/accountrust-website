import Image from "next/image";
import { getTranslations } from "next-intl/server";
import { asset, type StockPhoto as StockPhotoData } from "@/content/site";

export async function StockPhoto({
  photo,
  className = "aspect-[4/3]",
  priority = false,
  sizes = "(min-width: 768px) 50vw, 100vw",
}: {
  photo: StockPhotoData;
  className?: string;
  priority?: boolean;
  sizes?: string;
}) {
  const t = await getTranslations("photos");
  const c = await getTranslations("common");

  return (
    <figure className="min-w-0">
      <div className={`relative w-full overflow-hidden rounded-xl bg-mist ${className}`}>
        <Image
          src={asset(photo.src)}
          alt={t(photo.altKey)}
          fill
          priority={priority}
          sizes={sizes}
          className="object-cover"
        />
      </div>
      <figcaption className="mt-2 text-xs text-neutral-600">
        <span>{`${c("photoBy")} `}</span>
        <a href={photo.profile} className="underline" target="_blank" rel="noopener noreferrer">
          {photo.photographer}
        </a>
        <span>{` ${c("photoOn")} `}</span>
        <a href="https://unsplash.com" className="underline" target="_blank" rel="noopener noreferrer">
          Unsplash
        </a>
      </figcaption>
    </figure>
  );
}
