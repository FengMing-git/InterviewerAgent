import * as React from "react"
import { Slot } from "radix-ui"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "cn"

const badgeVariants = cva(
  "inline-flex w-fit shrink-0 items-center justify-center gap-1 overflow-hidden rounded-md border border-transparent px-2 py-0.5 text-[11px] leading-[1.6] font-semibold whitespace-nowrap transition-[color,background-color,border-color] [&>svg]:pointer-events-none [&>svg]:size-3",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground",
        secondary: "border-[#dfe8f2] bg-[#eff3f8] text-[#425c78]",
        destructive: "border-[#efcdd0] bg-[#fff1f2] text-[#ae343c]",
        outline: "border-[#d8e2ed] bg-card text-[#4c647f]",
        success: "border-[#c3e4d9] bg-[#edf9f5] text-[#187067]",
        warning: "border-[#efd8b2] bg-[#fff7e8] text-[#8a5a18]",
        info: "border-[#cadff7] bg-[#edf5ff] text-[#1c5eb5]",
        muted: "bg-muted text-muted-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

function Badge({
  className,
  variant,
  asChild = false,
  ...props
}: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot.Root : "span"
  return <Comp data-slot="badge" className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge, badgeVariants }
